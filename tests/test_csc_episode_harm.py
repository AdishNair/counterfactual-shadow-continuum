import contextlib
import copy
import io
import json
import math
import tempfile
import unittest
from pathlib import Path

from csc.sumo_interventions import ACTION_CHOICES
from experiments.csc_episode_harm import (
    cp_upper, gate_decision, live_choice, main, sensitivity, zero_harm_sample,
)

ALPHA = .05 / 4


def predicted(value=5., production='KEEP'):
    values = {action: 0. for action in ACTION_CHOICES}
    values['KEEP'], values['SWITCH_NOW'] = 0., value
    values[production] = 0.
    return values


def window(episode, epoch, harmful=False, value=5., production='KEEP'):
    values = predicted(value, production)
    reference = dict(values)
    reference['SWITCH_NOW'] = -1. if harmful else 1.
    seed = 900000 + int(''.join(filter(str.isdigit, episode)) or 0)
    return dict(row_id=f'{episode}:{epoch}', episode_id=episode, epoch=epoch,
                predictions={'corrected': dict(values), 'lane_fast': dict(values)},
                production_action=production, reference=reference,
                state={'queue_ns': epoch, 'queue_ew': 1, 'recent_arrivals': [0., 0.],
                       'phase_elapsed': 10, 'policy_context': {'pending_at_capture': 0},
                       'signal_phase': 'NS_GREEN', 'rng_seed': seed})


def calibration(episodes, harmful_epochs=()):
    return [window(episode, epoch, (episode, epoch) in harmful_epochs)
            for episode in episodes for epoch in (0, 1, 2)]


class EpisodeHarmTests(unittest.TestCase):
    def test_exact_zero_event_upper_uses_bonferroni(self):
        self.assertAlmostEqual(cp_upper(0, 32, ALPHA), 1 - ALPHA ** (1 / 32), places=12)
        rows = calibration([f'ep-{i:02}' for i in range(32)])
        decision = gate_decision(rows)
        expected = 1 - ALPHA ** (1 / 32)
        self.assertEqual(decision['selected_margin'], 0.)
        self.assertAlmostEqual(decision['bonferroni_alpha'], ALPHA, places=15)
        self.assertTrue(all(row['harmful_episodes'] == 0 for row in decision['margins']))
        for row in decision['margins']:
            self.assertAlmostEqual(row['upper'], expected, places=12)
            self.assertTrue(row['pass_target'])

    def test_upper_monotone_and_sensitivity_is_not_selection(self):
        self.assertGreater(cp_upper(0, 10, ALPHA), cp_upper(0, 20, ALPHA))
        self.assertLess(cp_upper(0, 20, ALPHA), cp_upper(1, 20, ALPHA))
        self.assertLessEqual(cp_upper(1, 20, ALPHA), cp_upper(2, 20, ALPHA))
        self.assertGreater(zero_harm_sample(.05, ALPHA), zero_harm_sample(.20, ALPHA))
        table = sensitivity()
        self.assertEqual([row['target'] for row in table], [.05, .10, .15, .20])
        self.assertEqual(next(row for row in table if row['target'] == .15)['zero_harm_episodes'],
                         math.ceil(math.log(ALPHA) / math.log(.85)))
        self.assertNotIn('selected_margin', table[0])

    def test_low_sample_fallback_and_invalid_evidence_abstain(self):
        low = gate_decision(calibration(['ep-0', 'ep-1']))
        self.assertIsNone(low['selected_margin'])
        self.assertEqual(low['reason'], 'no fixed margin met target')
        base = window('ep-0', 0)
        cases = []
        nonfinite = copy.deepcopy(base); nonfinite['predictions']['corrected']['KEEP'] = math.inf; cases.append(nonfinite)
        missing = copy.deepcopy(base); del missing['predictions']['corrected']['KEEP']; cases.append(missing)
        invalid = copy.deepcopy(base); invalid['production_action'] = 'INVALID'; cases.append(invalid)
        flag = copy.deepcopy(base); flag['evidence_valid'] = False; cases.append(flag)
        for row in cases:
            decision = gate_decision([row, window('ep-0', 1), window('ep-0', 2)])
            self.assertIsNone(decision['selected_margin'])
            self.assertEqual(decision['reason'], 'invalid inference evidence')
            self.assertTrue(decision['issues'])
            self.assertIsNone(live_choice(row, 0.))

    def test_corrupt_calibration_is_rejected(self):
        rows = calibration(['ep-0', 'ep-1'])
        with self.assertRaisesRegex(ValueError, 'duplicated calibration window'):
            gate_decision(rows + [copy.deepcopy(rows[0])])
        with self.assertRaisesRegex(ValueError, 'exactly epochs'):
            gate_decision([row for row in rows if not (row['episode_id'] == 'ep-0' and row['epoch'] == 2)])
        duplicate_id = calibration(['ep-0', 'ep-1'])
        duplicate_id[1]['row_id'] = duplicate_id[0]['row_id']
        with self.assertRaisesRegex(ValueError, 'duplicated calibration row_id'):
            gate_decision(duplicate_id)

    def test_label_is_any_harm_in_a_complete_episode(self):
        rows = calibration(['ep-0', 'ep-1'], {('ep-0', 0), ('ep-0', 1)})
        decision = gate_decision(rows)
        first = decision['margins'][0]
        self.assertEqual((first['harmful_episodes'], first['episodes']), (1, 2))
        self.assertEqual(first['upper'], 1.)

    def test_live_selection_is_reference_blind(self):
        row = window('ep-0', 0)
        reference = row.pop('reference')
        self.assertEqual(live_choice(row, 0.), 'SWITCH_NOW')
        row['reference'] = {action: -value for action, value in reference.items()}
        self.assertEqual(live_choice(row, 0.), 'SWITCH_NOW')

    def test_cli_seals_result_outside_input_archive(self):
        training = []
        for i in range(4):
            for epoch in (0, 1, 2):
                values = predicted(5.)
                training.append(dict(row_id=f'train-{i}:{epoch}', episode_id=f'train-{i}', epoch=epoch,
                                     predictions={'lane_fast': dict(values)}, reference=dict(values),
                                     production_action='KEEP',
                                     state={'queue_ns': epoch, 'queue_ew': 1, 'recent_arrivals': [0., 0.],
                                            'phase_elapsed': 10, 'policy_context': {'pending_at_capture': 0},
                                            'signal_phase': 'NS_GREEN', 'rng_seed': 800000 + i}))
        rows = calibration([f'ep-{i}' for i in range(4)])
        spec = dict(version='test', lane_model='lane_fast', training=training, calibration=rows)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / 'input'
            archive.mkdir()
            frozen = archive / 'frozen.json'
            frozen.write_text(json.dumps(spec), encoding='utf-8')
            output = root / 'output'
            with contextlib.redirect_stdout(io.StringIO()):
                main(['--frozen', str(frozen), '--output', str(output)])
            report = json.loads((output / 'report.json').read_text(encoding='utf-8'))
            manifest = json.loads((output / 'manifest.json').read_text(encoding='utf-8'))
            self.assertEqual(manifest['status'], 'passed')
            self.assertTrue(report['independence']['independence_verified'])
            self.assertTrue(report['corrected_recomputation']['verified'])
            self.assertFalse(str(archive) in str(output))


if __name__ == '__main__':
    unittest.main()
