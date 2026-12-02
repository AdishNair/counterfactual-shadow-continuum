import tempfile
import unittest
from pathlib import Path

from experiments.csc_method_improvement import GATE_CANDIDATES, candidate_choices, metrics
from experiments.csc_regime_residual import advice, threshold
from experiments.sumo_lane_predictor import lane_snapshot, live_snapshot, lane_trace, predict


class MethodImprovementTests(unittest.TestCase):
    def test_snapshot_and_live_projection_match_and_ignore_future_departures(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'state.xml'
            path.write_text('''<snapshot time="100">
                <vehicle id="N-5" depart="5" pos="90 85 12" speed="0 1"/>
                <vehicle id="E-99" depart="99"/>
                <vehicle id="S-100" depart="100"/>
                <lane id="N_in_0"><vehicles value="N-5"/></lane>
                </snapshot>''', encoding='utf-8')
            live = {'vehicles': {'N-5': {'lane': 'N_in_0', 'lane_position': 90., 'speed': 0.}},
                    'pending_ids': ['E-99']}
            self.assertEqual(lane_snapshot(path), live_snapshot(live))

    def test_lane_service_uses_plan_and_startup(self):
        snapshot = live_snapshot({'vehicles': {}, 'pending_ids': ['N-1', 'N-2']})
        state = dict(signal_phase='EW_GREEN', phase_elapsed=15, recent_arrivals=[0., 0.])
        trace = lane_trace(state, snapshot, 'SWITCH_NOW')
        self.assertEqual(trace[:6], [(2., 0., 0.)] * 6)
        self.assertAlmostEqual(trace[6][2], .48)
        scores = predict(state, snapshot)
        self.assertGreater(scores['SWITCH_NOW'], scores['SWITCH_AFTER_5'])
        self.assertGreater(scores['SWITCH_AFTER_5'], scores['KEEP'])

    def test_gate_decision_blind_to_current_outcomes(self):
        state = dict(signal_phase='EW_GREEN', phase_elapsed=15, recent_arrivals=[0., 0.])
        pred = predict(state, live_snapshot({'vehicles': {}, 'pending_ids': ['N-1', 'N-2']}))
        row = dict(predictions={'lane': pred}, production_action='KEEP', reference=pred)
        calibration = [dict(row, row_id=str(i), episode_id=str(i)) for i in range(20)]
        target = dict(row, row_id='test', episode_id='fresh')
        corrupted = dict(target, reference={a: -v for a, v in pred.items()})
        first, _ = candidate_choices([target], calibration, 'lane')
        second, _ = candidate_choices([corrupted], calibration, 'lane')
        self.assertEqual({m: v[0][0] for m, v in first.items()}, {m: v[0][0] for m, v in second.items()})
        result = metrics([target], [pred])
        self.assertEqual((result['differential_mae'], result['pairwise_accuracy'], result['regret']), (0., 1., 0.))
        calibration = [dict(r, predictions={'corrected': pred}) for r in calibration]
        target['predictions']['corrected'] = pred
        offline, _ = candidate_choices([target], calibration, 'corrected')
        for rule in GATE_CANDIDATES:
            online = advice(pred, 'KEEP', target['row_id'], rule, threshold(calibration, rule))
            self.assertEqual(online is not None, offline[rule][0][0])


if __name__ == '__main__':
    unittest.main()
