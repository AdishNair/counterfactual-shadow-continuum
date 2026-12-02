from dataclasses import asdict
from pathlib import Path
import tempfile
import unittest

from csc.contracts import Anchor, Branch, StateCaptureEngine
from csc.domains import actions
from csc.sumo_interventions import (DOMAIN,ACTION_CHOICES,InterventionState,plan,action_distance,metrics,restore,phase_age,snapshot_pending)
from experiments.action_transfer_g0 import different,check_backlog


class InterventionTests(unittest.TestCase):
    def test_static_clock_requires_exact_contract(self):
        self.assertEqual(phase_age(100,100084,100000),16)
        for args in ((100,100084,99999),(100,100101,100000),(100,100084.1,100000)):
            with self.assertRaises(ValueError):phase_age(*args)

    def state(self):
        return InterventionState(phase_elapsed=16,input_sequence_watermark=99,
            policy_context=dict(adapter_contract=DOMAIN,observed_at=100,input_semantics='past-insertions-forecast',
                                forecast_window_s=20,pending_at_capture=0))

    def test_five_distinct_legal_plans(self):
        for phase in ('NS_GREEN','EW_GREEN'):
            plans=[plan(a,phase,16,40) for a in ACTION_CHOICES]
            self.assertEqual(len({str(p) for p in plans}),5)
            for p in plans:
                self.assertEqual(len(p),40)
                if any(c=='yellow' for c,s in p):
                    self.assertEqual(sum(c=='yellow' for c,s in p),3)
                    self.assertEqual(sum(c=='all_red' for c,s in p),1)
                    self.assertGreaterEqual(sum(c=='green' and s!=phase for c,s in p),5)
        with self.assertRaises(ValueError):plan('SWITCH_NOW','NS_GREEN',2,40)
        with self.assertRaises(ValueError):plan('SWITCH_AFTER_15','NS_GREEN',16,20)
        self.assertEqual(action_distance('KEEP','KEEP','NS_GREEN',16,40),0)

    def test_anchor_codec_and_public_feature_boundary(self):
        state=self.state();anchor=StateCaptureEngine().capture(state,'g0-test',0)
        self.assertEqual(asdict(anchor.hydrate()),asdict(state))
        self.assertEqual(actions(DOMAIN),ACTION_CHOICES)
        Branch('a','g0-test',0,'SHADOW','SWITCH_AFTER_10',anchor.snapshot_id,100,139,DOMAIN)
        state.policy_context['future_demand']=[]
        with self.assertRaises(ValueError):state.validate()
        with self.assertRaises(ValueError):Anchor('0'*64,anchor.payload).hydrate()

    def test_pending_included_and_accounted(self):
        row=dict(time=101,queue_ns=2,queue_ew=3,pending_insertions=4,pending_ids=['N-100'],
                 inserted=[],arrived=[],signal='GGrr',delay_vehicle_seconds=2)
        self.assertEqual(metrics([row])['utility'],-9)
        check_backlog([row],[],{100:['N-100']})
        with self.assertRaises(RuntimeError):check_backlog([row],[],{})
        self.assertEqual(different({'x':1.0},{'x':1.0000000000000002}),['/x'])

    def test_tampered_snapshot_rejected_before_connection_access(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'snapshot.xml';path.write_text('tampered')
            with self.assertRaises(ValueError):restore(None,[],path,'0'*64,Path(d)/'log')

    def test_snapshot_backlog_excludes_active_and_future(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.xml'
            path.write_text('<snapshot time="100"><vehicle id="a" depart="10"/>'
                            '<vehicle id="b" depart="20"/><vehicle id="c" depart="100"/>'
                            '<lane><vehicles value="a"/></lane></snapshot>')
            self.assertEqual(snapshot_pending(path),['b'])


if __name__=='__main__':unittest.main()
