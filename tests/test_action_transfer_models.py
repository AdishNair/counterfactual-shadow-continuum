import unittest
from experiments.action_transfer_models import ResidualPredictor,ErrorScale


class ModelTests(unittest.TestCase):
    def rows(self):
        return [dict(episode_id=str(i),row_id=str(i)+':0',epoch=0,state=dict(queue_ns=i,queue_ew=10,phase_elapsed=16,
            recent_arrivals=[.2,.2],signal_phase='NS_GREEN',policy_context=dict(pending_at_capture=0)),
            production_action='KEEP',predictions={'c':{'KEEP':-5.,'SWITCH_NOW':-4.}},
            reference={'KEEP':-6.,'SWITCH_NOW':-4.5}) for i in range(6)]

    def test_training_only_model_and_heldout_reference_blindness(self):
        rows=self.rows();p=ResidualPredictor(rows,'c');test={**rows[0],'episode_id':'new'}
        expected=p.predict(test)
        test['reference']={'KEEP':-1e9,'SWITCH_NOW':1e9}
        self.assertEqual(p.predict(test),expected)
        self.assertGreaterEqual(p.disagreement(test),0)
        scale=ErrorScale(rows,p);self.assertGreaterEqual(scale.scale(test,'SWITCH_NOW',0),.25)
        without=ErrorScale(rows,p,use_mirror=False)
        self.assertEqual(without.scale(test,'SWITCH_NOW',0),without.scale(test,'SWITCH_NOW',1e9))


if __name__=='__main__':unittest.main()
