import unittest
from pathlib import Path

from csc.sumo_interventions import ACTION_CHOICES
from experiments.action_transfer_models import ResidualPredictor
from experiments.csc_differential_advice import (
    analyse, decision_quantile, exclude_historical_test_rows, ordinary_calibration_folds, outer_gate_choices,
    pair_scale, pair_scale_table, robust_choice, robust_prediction, summary,
)


class FixedPredictor:
    def __init__(self, values):
        self.values = values

    def predict(self, row, exclude_episode=None):
        return self.values[row['row_id']]


def make_rows(prefix, episodes, epochs=2):
    rows = []
    for episode in range(episodes):
        for epoch in range(epochs):
            base = 10. + episode + .1 * epoch
            raw = {'KEEP': base - 4., 'SWITCH_NOW': base, 'SWITCH_AFTER_5': base + 1.5,
                   'SWITCH_AFTER_10': base - 1., 'SWITCH_AFTER_15': base - 2.}
            reference = {a: v + (.2 if a == 'SWITCH_AFTER_5' else -.1 if a == 'KEEP' else 0.)
                         for a, v in raw.items()}
            rows.append(dict(
                episode_id=f'{prefix}-{episode:02}', row_id=f'{prefix}-{episode:02}:{epoch}', epoch=epoch,
                state=dict(queue_ns=episode, queue_ew=epoch, recent_arrivals=[.1 + .01 * episode, .2],
                           phase_elapsed=10 + epoch, signal_phase='NS_GREEN',
                           policy_context=dict(pending_at_capture=0)),
                production_action='SWITCH_NOW', predictions={'lane_fast': raw}, reference=reference))
    return rows


class DifferentialAdviceTests(unittest.TestCase):
    def test_predictions_and_gate_are_reference_blind(self):
        training = make_rows('train', 6)
        query = make_rows('cal', 3)
        predictor = ResidualPredictor(training, 'lane_fast')
        table = pair_scale_table(training, predictor)
        predictions = {row['row_id']: robust_prediction(row, training, predictor=predictor) for row in query}
        row = query[0]
        before = robust_prediction(row, training, predictor=predictor)
        corrupted = dict(row, reference={action: -1e6 * (i + 1) for i, action in enumerate(ACTION_CHOICES)})
        self.assertEqual(before, robust_prediction(corrupted, training, predictor=predictor))
        fitted = [r for r in query if r['episode_id'] != row['episode_id']]
        quantile = decision_quantile(fitted, predictions, table)
        self.assertEqual(robust_choice(row, before, table, quantile)[0],
                         robust_choice(corrupted, before, table, quantile)[0])
        self.assertEqual(predictions[row['row_id']], before)

    def test_ordered_pair_scale_shrinks_toward_global(self):
        empty = {action: 0. for action in ACTION_CHOICES}
        rows = [
            dict(row_id='a', episode_id='a', production_action='KEEP',
                 reference={**empty, 'SWITCH_NOW': 10.},
                 predictions={'lane_fast': {**empty, 'SWITCH_NOW': 12.}}),
            dict(row_id='b', episode_id='b', production_action='SWITCH_NOW',
                 reference={**empty, 'SWITCH_NOW': 1.},
                 predictions={'lane_fast': {**empty, 'SWITCH_NOW': 1., 'KEEP': 4.}}),
        ]
        table = pair_scale_table(rows, FixedPredictor({row['row_id']: row['predictions']['lane_fast'] for row in rows}))
        self.assertAlmostEqual(table['global_scale'], .75)
        self.assertAlmostEqual(pair_scale(table, 'KEEP', 'SWITCH_NOW'), 5.75 / 6)
        self.assertAlmostEqual(pair_scale(table, 'SWITCH_NOW', 'KEEP'), 7.75 / 6)
        self.assertEqual(table['counts'][('KEEP', 'SWITCH_NOW')], 1)
        self.assertEqual(table['counts'][('SWITCH_NOW', 'KEEP')], 1)
        flat = [dict(rows[0], row_id='flat', episode_id='flat', reference=empty,
                     predictions={'lane_fast': dict(empty)})]
        floor = pair_scale_table(flat, FixedPredictor({'flat': empty}))
        self.assertEqual(floor['global_scale'], .25)
        self.assertEqual(set(floor['scales'].values()), {.25})

    def test_outer_calibration_ignores_heldout_labels(self):
        training = make_rows('train', 6)
        query = make_rows('cal', 4)
        predictor = ResidualPredictor(training, 'lane_fast')
        for row in query:
            row['predictions']['corrected'] = predictor.predict(row)
        table = pair_scale_table(training, predictor)
        predictions = {row['row_id']: robust_prediction(row, training, predictor=predictor) for row in query}
        episode = query[0]['episode_id']
        holdout = [row for row in query if row['episode_id'] == episode]
        fitted = [row for row in query if row['episode_id'] != episode]
        quantile = decision_quantile(fitted, predictions, table)
        expected = [robust_choice(row, predictions[row['row_id']], table, quantile)[0] for row in holdout]
        corrupted = [dict(row, reference={action: 1e6 * (i + 1) for i, action in enumerate(ACTION_CHOICES)})
                     if row['episode_id'] == episode else row for row in query]
        self.assertEqual(decision_quantile(fitted, predictions, table), quantile)
        self.assertEqual([robust_choice(row, predictions[row['row_id']], table, quantile)[0]
                          for row in corrupted if row['episode_id'] == episode], expected)
        baseline = {row['row_id']: row['predictions']['corrected'] for row in query}
        choices = outer_gate_choices(query, predictions, table, baseline)
        self.assertEqual([choice[0] for row, choice in zip(query, choices['robust'], strict=True)
                          if row['episode_id'] == episode], expected)
        baseline_quantile = decision_quantile(fitted, baseline, table)
        baseline_expected = [robust_choice(row, baseline[row['row_id']], table, baseline_quantile)[0]
                             for row in holdout]
        self.assertEqual([choice[0] for row, choice in zip(query, choices['corrected_pair_scaled'], strict=True)
                          if row['episode_id'] == episode], baseline_expected)

    def test_benefit_rate_counts_only_strict_positive_truth(self):
        rows = make_rows('cal', 2)
        result = summary(rows, [(True, 2., None), (True, 0., None),
                                (True, -1., None), (False, 100., None)])
        self.assertEqual(result['beneficial'], 1)
        self.assertAlmostEqual(result['benefit_rate_per_advised'], 1 / 3)
        self.assertAlmostEqual(result['gain_per_advised'], 1 / 3)
        self.assertEqual((result['harmful'], result['harm_per_advised']), (1, 1 / 3))
        self.assertEqual(result['gain_per_all'], .25)

    def test_historical_calibration_folds_hold_out_ordinary_query(self):
        raw = []
        for episode in range(3):
            raw.extend(dict(row_id=f'calibration-{episode:02}:{epoch}', episode_id=f'calibration-{episode:02}',
                            split='calibration', epoch=epoch) for epoch in range(2))
        raw.extend(dict(row_id=f'shift-{episode:02}:0', episode_id=f'shift-{episode:02}', split='shift', epoch=0)
                   for episode in range(2))
        calibration, folds = ordinary_calibration_folds(raw)
        self.assertEqual(len(calibration), 6)
        self.assertEqual(set(folds), {'calibration-00', 'calibration-01', 'calibration-02'})
        self.assertFalse(any(row['episode_id'] == 'calibration-01' for row in folds['calibration-01']))
        self.assertEqual(len(folds['calibration-01']), 4)

    def test_historical_test_rows_excluded_by_raw_row_id(self):
        raw = [dict(row_id='test-00:0', split='test'),
               dict(row_id='train-00:0', split='train'),
               dict(row_id='test-00:0', split='train'),
               dict(row_id='shift-00:0', split='shift')]
        kept, test_ids = exclude_historical_test_rows(raw)
        self.assertEqual(test_ids, {'test-00:0'})
        self.assertEqual([row['row_id'] for row in kept], ['train-00:0', 'shift-00:0'])

    def test_zero_advice_denominators(self):
        rows = make_rows('cal', 2)
        result = summary(rows, [(False, 0., None)] * len(rows))
        self.assertEqual((result['advised'], result['coverage'], result['beneficial']), (0, 0., 0))
        self.assertEqual((result['harm_per_all'], result['gain_per_all'], result['utility']), (0., 0., 0.))
        for key in ('harm_per_advised', 'benefit_rate_per_advised', 'gain_per_advised'):
            self.assertIsNone(result[key])

    def test_output_cannot_be_created_inside_inputs(self):
        for output in (Path('frozen/child'), Path('raw/child')):
            with self.assertRaisesRegex(ValueError, 'immutable input archives'):
                analyse(Path('frozen/frozen.json'), Path('raw'), output)


if __name__ == '__main__':
    unittest.main()
