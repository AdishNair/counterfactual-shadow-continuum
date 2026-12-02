"""Focused checks for the frozen-gate figure transformations."""
import unittest

from csc.sumo_interventions import ACTION_CHOICES
from experiments.csc_decision_figures import (
    COVERAGE_TARGETS, coverage_curve, differential_mae, fixed_choice, fixed_limit,
)
from experiments.csc_method_improvement import selected


def row(identifier, production='KEEP', corrected=None, reference=None):
    values = {action: 9. for action in ACTION_CHOICES} | {'KEEP': 10.}
    truth = {action: 8. for action in ACTION_CHOICES} | {'KEEP': 10.}
    return dict(row_id=f'episode:{identifier}', production_action=production,
                predictions={'corrected': values | (corrected or {})},
                reference=truth | (reference or {}))


def calibration(size=10):
    return [row(i, corrected={'KEEP': 10., 'SWITCH_NOW': 10. + i + 1.},
                reference={'KEEP': 10., 'SWITCH_NOW': 10. + i + 1.}) for i in range(size)]


class FixedGateTest(unittest.TestCase):
    def test_every_fixed_coverage_target_keeps_positive_advantage_only(self):
        cal = calibration()
        negative = row('negative', corrected={'KEEP': 10., 'SWITCH_NOW': 9.})
        positive = row('positive', corrected={'KEEP': 10., 'SWITCH_NOW': 12.})
        rows = [positive, negative]
        for target in COVERAGE_TARGETS:
            limit = fixed_limit(cal, target)
            for candidate in rows:
                chosen = fixed_choice(candidate, limit)
                if chosen is not None:
                    self.assertGreater(selected(candidate, candidate['predictions']['corrected'])[1], 0.)
            self.assertIsNone(fixed_choice(negative, limit))
        self.assertIsNotNone(fixed_choice(positive, fixed_limit(cal, 1.)))

    def test_zero_advice_leaves_selective_harm_missing_not_zero(self):
        cal = calibration()
        rows = [row(i, corrected={'KEEP': 10., 'SWITCH_NOW': 9.}) for i in range(3)]
        for point in coverage_curve(rows, cal):
            self.assertEqual(point['advised'], 0)
            self.assertEqual(point['actual_coverage'], 0.)
            self.assertIsNone(point['selective_harm'])
            self.assertEqual(point['utility'], 0.)

    def test_differential_mae_pairs_each_alternative(self):
        candidate = row('paired', corrected={'KEEP': 10., 'SWITCH_NOW': 12.},
                        reference={'SWITCH_NOW': 11., 'SWITCH_AFTER_5': 9., 'SWITCH_AFTER_10': 9.,
                                   'SWITCH_AFTER_15': 9.})
        errors = differential_mae([candidate], [candidate['predictions']['corrected']])
        self.assertEqual(errors['SWITCH_NOW'], 1.)
        self.assertEqual(errors['SWITCH_AFTER_5'], 0.)
        self.assertNotIn('KEEP', errors)


if __name__ == '__main__':
    unittest.main()
