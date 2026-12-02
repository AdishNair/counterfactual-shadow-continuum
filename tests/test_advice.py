from dataclasses import asdict, replace
import unittest

from csc.advice import (AdviceEvidence, Calibration, EpisodeResiduals, PastMirror, Prediction, advise, calibrate)
from csc.contracts import digest


class AdviceTests(unittest.TestCase):
    def calibration(self,n=19):
        return calibrate([EpisodeResiduals(str(i),i,(1.,2.)) for i in range(n)],model_id='m',utility_id='u',
            action_contract_id='actions',population_id='development-population',alpha=.1,fitted_at=100,source_hash=digest('source'))

    def evidence(self):
        def p(a,u):
            return Prediction('b-'+a,a,'MIRROR' if a=='keep' else 'SHADOW',u,digest('anchor'),'m','u',201,
                              'REPORTED','ESTIMATED',True,digest(a))
        return AdviceEvidence('d',digest('anchor'),200,202,203,'keep',('keep','a','b'),'m','u','actions',
                              'development-population',(p('keep',1.),p('a',4.),p('b',3.)))

    def test_optimistic_max_and_strict_positive_lower_advantage(self):
        c,e=self.calibration(),self.evidence()
        self.assertEqual(c.rank,18);self.assertEqual(c.bound,2)
        r=advise(e,c)
        self.assertEqual((r['decision'],r['proposed_action']),('ADVISE','a'))
        self.assertFalse(r['automatic_actuation'])
        self.assertFalse(next(p for p in r['candidates'] if p['action']=='b')['passes'])

    def test_no_finite_bound_and_duplicate_episodes(self):
        self.assertIsNone(self.calibration(2).bound)
        self.assertEqual(advise(self.evidence(),self.calibration(2))['decision'],'ABSTAIN')
        with self.assertRaises(ValueError):
            calibrate([EpisodeResiduals('x',1,(1,))]*2,model_id='m',utility_id='u',action_contract_id='a',
                      population_id='p',alpha=.1,fitted_at=2,source_hash=digest('s'))

    def test_invalid_missing_expired_and_future_history_abstain(self):
        e,c=self.evidence(),self.calibration()
        bad=[replace(e,predictions=e.predictions[:-1]),replace(e,advice_at=204),
             replace(e,model_id='other'),replace(e,anchor_hash='tampered'),
             replace(e,past_mirrors=(PastMirror('current',200,201,0.),)),
             replace(e,predictions=(replace(e.predictions[0],integrity_verified=False),)+e.predictions[1:]),
             replace(e,predictions=(replace(e.predictions[0],utility=float('nan')),)+e.predictions[1:]),
             replace(e,predictions=(replace(e.predictions[0],provenance='REALISED'),)+e.predictions[1:])]
        for value in bad:
            r=advise(value,c);self.assertEqual(r['decision'],'ABSTAIN')

    def test_strict_feature_codec(self):
        e=self.evidence();self.assertEqual(AdviceEvidence.from_dict(asdict(e)),e)
        for key in ('future_demand','current_mirror_error','reference_outcomes','scenario_label'):
            with self.assertRaises(TypeError):AdviceEvidence.from_dict({**asdict(e),key:0})

    def test_valid_history_is_diagnostic_only(self):
        e=self.evidence();c=self.calibration()
        h=replace(e,past_mirrors=(PastMirror('past',150,151,1e20),))
        self.assertEqual(advise(e,c)['proposed_action'],advise(h,c)['proposed_action'])
        self.assertFalse(advise(h,c)['mirror_history_used_directly'])

    def test_scale_bound_requires_bound_artifact_identity(self):
        e,c=self.evidence(),self.calibration()
        e=replace(e,predictions=(e.predictions[0],replace(e.predictions[1],error_scale=2),e.predictions[2]))
        self.assertEqual(advise(e,c)['decision'],'ABSTAIN')
        e=replace(e,scale_id='trained-scale');c=replace(c,scale_id='trained-scale')
        self.assertEqual(advise(e,c)['decision'],'ABSTAIN')
        self.assertTrue(advise(e,c)['evidence_valid'])


if __name__=='__main__':unittest.main()
