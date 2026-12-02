import unittest

from experiments.csc_causal_demand import (
    anchored_rates, demand_rates, due_tick, intended_rates, rate_variants,
)


def trace(anchor_time, entries, window=20):
    """Rows for ticks anchor-window .. anchor, plus (time, inserted, pending) entries."""
    rows = [dict(time=t, inserted=[], pending_ids=[]) for t in range(anchor_time - window, anchor_time + 1)]
    for time, inserted, pending in entries:
        row = next(r for r in rows if r['time'] == time)
        row['inserted'].extend(inserted)
        row['pending_ids'].extend(pending)
    return rows


def state(observed_at, arrivals=(0., 0.)):
    return dict(recent_arrivals=list(arrivals), policy_context=dict(observed_at=observed_at))


class CausalDemandTests(unittest.TestCase):
    def test_due_tick_boundaries(self):
        rows = trace(120, [(101, ['N-100'], []), (120, ['E-119'], ['S-99', 'W-120'])])
        self.assertEqual(demand_rates(rows, 120), [1 / 20, 1 / 20])
        self.assertEqual((due_tick('N-100'), due_tick('E-119')), (100, 119))

    def test_overdue_and_not_yet_due_ids_are_excluded(self):
        rows = trace(120, [(101, ['N-99'], []), (102, [], ['S-115']), (119, ['E-140'], []),
                           (120, [], ['W-139', 'N-98'])])
        self.assertEqual(demand_rates(rows, 120), [1 / 20, 0.])

    def test_inserted_and_pending_ids_are_deduplicated(self):
        rows = trace(120, [(101, [], ['S-115', 'S-115']), (102, [], ['S-115']),
                           (103, ['S-115', 'S-115'], ['S-115']), (119, ['E-116', 'E-116'], []),
                           (120, [], ['E-116'])])
        self.assertEqual(demand_rates(rows, 120), [1 / 20, 1 / 20])

    def test_directional_rates(self):
        rows = trace(140, [(125, ['N-121', 'S-122', 'E-123', 'W-124'], []),
                           (130, ['N-125', 'N-126'], ['E-127', 'W-128'])])
        self.assertEqual(demand_rates(rows, 140), [4 / 20, 4 / 20])
        self.assertEqual(demand_rates(trace(140, [(130, ['E-130'], ['N-131'])]), 140), [1 / 20, 1 / 20])

    def test_invalid_timing_is_rejected(self):
        rows = trace(120, [(110, ['N-110'], [])])
        for invalid in (rows[:-1], rows[2:], rows + [dict(time=121, inserted=[], pending_ids=[])],
                        [dict(rows[0], time=100.5)] + rows[1:]):
            with self.assertRaises(ValueError):
                demand_rates(invalid, 120)
        with self.assertRaises(ValueError):
            demand_rates(rows[:-1] + [dict(rows[-1], pending_ids=None)], 120)
        with self.assertRaises(ValueError):
            demand_rates(rows, 120.0)
        with self.assertRaises(ValueError):
            due_tick('X-1')

    def test_epoch_zero_falls_back_to_anchored_insertions(self):
        captured = state(100, (0.15, 0.35))
        self.assertEqual(intended_rates(captured, [], 0), [0.15, 0.35])
        self.assertEqual(anchored_rates(captured), [0.15, 0.35])
        variants = rate_variants(captured, [], 0)
        self.assertEqual(variants, {'insertion': [0.15, 0.35], 'demand': [0.15, 0.35],
                                    'blend': [0.15, 0.35]})
        with self.assertRaises(ValueError):
            intended_rates(captured, trace(100, []), 0)
        with self.assertRaises(ValueError):
            intended_rates(state(100, (0.15, -1.)), [], 0)

    def test_epoch_one_uses_only_the_preceding_window(self):
        rows = [dict(time=t, inserted=[], pending_ids=[]) for t in range(101, 141)]
        rows[0]['inserted'] = ['N-125']
        rows[19]['inserted'] = ['S-120']
        rows[20]['inserted'] = ['N-120']
        rows[-1]['pending_ids'] = ['E-139']
        current = state(140, (0.3, 0.2))
        variants = rate_variants(current, rows, 1)
        self.assertEqual(variants['demand'], [1 / 20, 1 / 20])
        self.assertAlmostEqual(variants['blend'][0], 0.175)
        self.assertAlmostEqual(variants['blend'][1], 0.125)
        self.assertEqual(variants, rate_variants(current, rows, 1))
        with self.assertRaises(ValueError):
            rate_variants(current, rows[:-1], 1)
        with self.assertRaises(ValueError):
            rate_variants(state(141, (0., 0.)), rows, 1)
        with self.assertRaises(ValueError):
            rate_variants(current, rows, 3)


if __name__ == '__main__':
    unittest.main()
