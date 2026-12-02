import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from csc.sumo_interventions import ACTION_CHOICES
from experiments.csc_risk_prospective import (
    CONFIDENCE, MARGINS, TARGET, WINDOWS_PER_EPISODE, allocate, freeze, gate_screen, margin_report,
    paired_utility, verify_allocation, verify_frozen, verify_seed_separation,
)


def window(episode, epoch, advantage=5., truth=1.):
    production = 'KEEP'
    predictions = {action: 0. for action in ACTION_CHOICES}
    reference = {action: 0. for action in ACTION_CHOICES}
    predictions['SWITCH_NOW'] = advantage
    reference['SWITCH_NOW'] = truth
    return dict(row_id=f'{episode}:{epoch}', episode_id=episode, epoch=epoch,
                production_action=production, predictions={'corrected': predictions},
                reference=reference, authoritative_trajectory_preserved=True)


def cohort(episodes, truth=1.):
    return [window(episode, epoch, truth=truth) for episode in episodes for epoch in (0, 1, 2)]


def prior_input(directory, training=()):
    path = Path(directory) / 'prior.json'
    path.write_text(json.dumps(dict(training=list(training), calibration=[], lane_model='lane-model',
                                    gate='production', development_manifest_sha256='development')), encoding='utf-8')
    return path


def freeze_without_sumo(prior, output, **options):
    with patch('experiments.csc_risk_prospective.environment',
               return_value=(Path('sumo'), Path('netconvert'), {'python': 'test'})):
        freeze(prior, output, **options)


class ProspectiveRiskTests(unittest.TestCase):
    def test_paired_utility_holds_regime_counts_fixed(self):
        allocation = {'a': {'regime': 'ordinary'}, 'b': {'regime': 'shift'}}
        rows = [dict(episode_id=e) for e in ('a', 'a', 'a', 'b', 'b', 'b')]
        advantage = [(True, 3., None)] * 3 + [(True, -1., None)] * 3
        self.assertEqual(paired_utility(rows, advantage, [(False, 0., None)] * 6, allocation),
                         {'gain': 1., 'ci95': [1., 1.]})

    def test_allocation_matches_frozen_protocol(self):
        episodes = allocate()
        self.assertEqual((TARGET, CONFIDENCE, MARGINS), (.15, .95, (0., .5, 1., 2.)))
        self.assertEqual(WINDOWS_PER_EPISODE, 3)
        self.assertEqual(len(episodes), 72)
        self.assertEqual(sum(e['role'] == 'calibration' for e in episodes), 48)
        self.assertEqual(sum(e['role'] == 'evaluation' for e in episodes), 24)
        for role, regime, count, base, split in (
                ('calibration', 'ordinary', 30, 761000, 'test'),
                ('calibration', 'shift', 18, 762000, 'shift'),
                ('evaluation', 'ordinary', 15, 763000, 'test'),
                ('evaluation', 'shift', 9, 764000, 'shift')):
            subset = [e for e in episodes if e['role'] == role and e['regime'] == regime]
            self.assertEqual(len(subset), count)
            self.assertEqual([e['seed'] for e in subset], list(range(base, base + count)))
            self.assertEqual({e['split'] for e in subset}, {split})
        shifted = [e for e in episodes if e['regime'] == 'shift']
        ordinary = [e for e in episodes if e['regime'] == 'ordinary']
        self.assertTrue(all(e['episode_id'].startswith('shift-') for e in shifted))
        self.assertFalse(any(e['episode_id'].startswith('shift-') for e in ordinary))
        self.assertEqual(verify_allocation(episodes), dict(calibration=48, evaluation=24, windows=216))
        corrupted = allocate()
        corrupted[0]['role'] = 'evaluation'
        with self.assertRaisesRegex(ValueError, 'allocation differs'):
            verify_allocation(corrupted)

    def test_seed_separation_rejects_historical_and_fresh_overlap(self):
        episodes = allocate()
        spec = dict(training=[dict(state=dict(rng_seed=700000))],
                    prior_calibration=[dict(state=dict(rng_seed=700001))])
        counts = verify_seed_separation(
            spec, [e['seed'] for e in episodes if e['role'] == 'calibration'],
            [e['seed'] for e in episodes if e['role'] == 'evaluation'])
        self.assertEqual((counts['calibration'], counts['evaluation']), (48, 24))
        with self.assertRaisesRegex(ValueError, 'share seeds'):
            verify_seed_separation(spec, calibration_seeds=[700000], evaluation_seeds=[763000])
        with self.assertRaisesRegex(ValueError, 'share seeds'):
            verify_seed_separation(spec, calibration_seeds=[761000], evaluation_seeds=[761000])
        with self.assertRaisesRegex(ValueError, 'share seeds'):
            verify_seed_separation(spec, evaluation_seeds=[707000], development_seeds=[707000])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            verify_seed_separation(spec, calibration_seeds=[761000, 761000])

    def test_seed_offset_keeps_allocation_shape_and_disjointness(self):
        base = allocate()
        shifted = allocate(20000)
        self.assertEqual(len(shifted), 72)
        self.assertEqual([e['episode_id'] for e in shifted], [e['episode_id'] for e in base])
        self.assertEqual([e['seed'] for e in shifted], [e['seed'] + 20000 for e in base])
        self.assertEqual(sorted(e['seed'] for e in shifted), list(range(781000, 781030))
                         + list(range(782000, 782018)) + list(range(783000, 783015))
                         + list(range(784000, 784009)))
        self.assertFalse({e['seed'] for e in shifted} & {e['seed'] for e in base})
        self.assertEqual(verify_allocation(shifted, 20000), dict(calibration=48, evaluation=24, windows=216))
        with self.assertRaisesRegex(ValueError, 'allocation differs'):
            verify_allocation(shifted)
        counts = verify_seed_separation(
            dict(training=[dict(state=dict(rng_seed=700000))], prior_calibration=[]),
            [e['seed'] for e in shifted if e['role'] == 'calibration'],
            [e['seed'] for e in shifted if e['role'] == 'evaluation'])
        self.assertEqual((counts['calibration'], counts['evaluation']), (48, 24))

    def test_freeze_records_offset_and_timeout_and_rejects_invalid_options(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            prior = prior_input(root)
            output = root / 'frozen-default'
            freeze_without_sumo(prior, output)
            spec = json.loads((output / 'frozen.json').read_text(encoding='utf-8'))
            default = allocate()
            self.assertEqual((spec['seed_offset'], spec['timeout_s']), (0, 1500))
            self.assertEqual(spec['episodes'], default)
            verify_allocation(spec['episodes'], spec['seed_offset'])
            self.assertEqual(json.loads((output / 'manifest.json').read_text(encoding='utf-8'))['status'],
                             'passed')

            successor = root / 'frozen-successor'
            freeze_without_sumo(prior, successor, seed_offset=20000, timeout_s=2100)
            spec = json.loads((successor / 'frozen.json').read_text(encoding='utf-8'))
            self.assertEqual((spec['seed_offset'], spec['timeout_s']), (20000, 2100))
            self.assertEqual(spec['episodes'], allocate(20000))
            self.assertFalse({e['seed'] for e in spec['episodes']} & {e['seed'] for e in default})
            self.assertEqual(verify_frozen(successor)['seed_offset'], 20000)

            for options in (dict(seed_offset=-1), dict(seed_offset=1.5), dict(timeout_s=0),
                            dict(timeout_s=-5), dict(timeout_s=2.5)):
                invalid = root / 'invalid'
                with self.assertRaises(ValueError):
                    freeze_without_sumo(prior, invalid, **options)
                self.assertFalse(invalid.exists(), options)

            overlap = root / 'frozen-overlap'
            overlapping = prior_input(root, training=[dict(state=dict(rng_seed=781000))])
            with self.assertRaisesRegex(ValueError, 'share seeds'):
                freeze_without_sumo(overlapping, overlap, seed_offset=20000)
            self.assertFalse((overlap / 'frozen.json').exists())

    def test_gate_abstains_when_no_margin_is_supported(self):
        decision = gate_screen(cohort([f'ep-{i:02d}' for i in range(48)], truth=-1.))
        self.assertEqual(decision['status'], 'abstained')
        self.assertEqual(decision['reason'], 'no fixed margin met target')
        self.assertIsNone(decision['selected_margin'])
        self.assertTrue(all(row['harmful_episodes'] == 48 for row in decision['margins']))

    def test_zero_event_p_values_are_adjusted_and_select_margin(self):
        decision = gate_screen(cohort([f'ep-{i:02d}' for i in range(48)]))
        self.assertEqual(decision['status'], 'selected')
        self.assertEqual(decision['selected_margin'], 0.)
        expected = .85 ** 48
        for row in margin_report(decision, TARGET):
            self.assertAlmostEqual(row['zero_event_p_value'], expected, places=15)
            self.assertAlmostEqual(row['adjusted_zero_event_p_value'], 4 * expected, places=15)
            self.assertEqual(row['screen'], 'pass')
            self.assertTrue(row['pass_target'])


if __name__ == '__main__':
    unittest.main()
