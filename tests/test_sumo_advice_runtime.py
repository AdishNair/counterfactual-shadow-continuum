from copy import deepcopy
from dataclasses import asdict, replace
import time
import unittest

from csc.advice import EpisodeResiduals, admitted_evidence, advise, calibrate, worker_contract
from csc.branches import BranchManager, MultiBranchScheduler, execute_shadow
from csc.contracts import Config, StateCaptureEngine, digest
from csc.sumo_interventions import DOMAIN, InterventionState, forecast_events


class SumoAdviceRuntimeTests(unittest.TestCase):
    def fixture(self):
        state=InterventionState(phase_elapsed=16,input_sequence_watermark=99,recent_arrivals=[.3,.4],
            policy_context=dict(adapter_contract=DOMAIN,observed_at=100,input_semantics='past-insertions-forecast',
                                forecast_window_s=20,pending_at_capture=0))
        anchor=StateCaptureEngine().capture(state,'online-test',0)
        cfg=Config(domain_id=DOMAIN,duration_epochs=1,warmup_epochs=0,horizon_ticks=40,shadow_count=4,
                   execution_mode='asynchronous',worker_mode='warm',max_shadow_slots=2,
                   shadow_timeout_s=5).validate()
        return cfg,anchor,MultiBranchScheduler().plan(anchor,cfg,'online-test',0,'KEEP'),forecast_events(anchor,40)

    def test_future_realization_rejected_at_worker(self):
        cfg,a,b,events=self.fixture()
        request=dict(anchor=a.envelope(),config=asdict(cfg),branch=asdict(b[1]),events=[asdict(e) for e in events])
        result=execute_shadow(request)
        self.assertEqual(result['provenance'],'ESTIMATED')
        request['events'][0]['arrivals_ns']+=1
        with self.assertRaisesRegex(ValueError,'anchor-frozen'):execute_shadow(request)
        request['branch']=asdict(b[0])
        with self.assertRaises(PermissionError):execute_shadow(request)

    def test_action_specific_credit_affects_switch_not_keep_mirror(self):
        cfg,a,branches,events=self.fixture()
        def estimate(branch,credit):
            return execute_shadow(dict(anchor=a.envelope(),config=asdict(replace(cfg,intervention_transition_credit=credit)),
                                       branch=asdict(branch),events=[asdict(e) for e in events]))['metrics']['utility']
        self.assertEqual(estimate(branches[1],0),estimate(branches[1],1))
        switch=next(b for b in branches if b.role=='SHADOW' and b.action=='SWITCH_NOW')
        self.assertNotEqual(estimate(switch,0),estimate(switch,1))

    def test_real_warm_and_cold_workers_feed_gate_without_reference_outcomes(self):
        outputs=[]
        for mode in ('warm','cold'):
            cfg,anchor,branches,events=self.fixture();cfg=replace(cfg,worker_mode=mode)
            model=worker_contract(cfg)
            # Synthetic fixture calibrates API behavior only, never research performance.
            c=calibrate([EpisodeResiduals(str(i),i,(1.,)) for i in range(19)],**model,
                population_id='test-only',alpha=.1,fitted_at=100,source_hash=digest('unit-fixture'))
            manager=BranchManager(cfg)
            try:
                anchored=time.time();rows=manager.collect(manager.launch(branches[1:],anchor,events));received=time.time()
                self.assertTrue(all(r and r['status']=='REPORTED' for r in rows),rows)
                e=admitted_evidence(manager=manager,anchor=anchor,branches=branches,events=events,results=rows,
                    calibration=c,anchored_at=anchored,available_at=received,advice_at=received,expires_at=received+1)
                r=advise(e,c);self.assertTrue(r['evidence_valid']);self.assertEqual(len(r['candidates']),4)
                outputs.append([(x['action'],x['trace'],x['metrics']) for x in rows])
                missing=admitted_evidence(manager=manager,anchor=anchor,branches=branches,events=events,results=rows[:-1],
                    calibration=c,anchored_at=anchored,available_at=received,advice_at=received,expires_at=received+1)
                self.assertEqual(advise(missing,c)['decision'],'ABSTAIN')
                corrupted=deepcopy(rows);corrupted[0]['anchor_hash']='0'*64
                invalid=admitted_evidence(manager=manager,anchor=anchor,branches=branches,events=events,results=corrupted,
                    calibration=c,anchored_at=anchored,available_at=received,advice_at=received,expires_at=received+1)
                self.assertEqual(advise(invalid,c)['decision'],'ABSTAIN')
                with self.assertRaisesRegex(ValueError,'does not match'):
                    admitted_evidence(manager=manager,anchor=anchor,branches=branches,events=events,results=rows,
                        calibration=replace(c,model_id='foreign'),anchored_at=anchored,available_at=received,
                        advice_at=received,expires_at=received+1)
            finally:manager.close()
            self.assertTrue(manager.resource_state()['cleanup_complete'])
        self.assertEqual(outputs[0],outputs[1])


if __name__=='__main__':unittest.main()
