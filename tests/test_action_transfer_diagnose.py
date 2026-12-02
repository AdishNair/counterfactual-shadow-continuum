import copy
import unittest
from experiments.action_transfer_diagnose import opportunity, prediction_diagnostic, calibration_diagnostic


class DiagnosisTests(unittest.TestCase):
    def test_differential_and_opportunity_denominators(self):
        row=dict(row_id='e:0',episode_id='e',production_action='p',reference={'p':0.,'a':-2.,'b':3.})
        original=copy.deepcopy(row)
        d=prediction_diagnostic([row],{'e:0':{'p':2.,'a':5.,'b':1.}})
        self.assertEqual(d['differential_error']['mean'],.5)
        self.assertEqual(d['differential_mae'],4.5)
        self.assertEqual(d['harmful_positive_top_alternative'],1)
        self.assertEqual(opportunity([row])['beneficial'],1)
        self.assertEqual(row,original)

    def test_episode_quantile_is_second_largest(self):
        c=dict(scores=list(range(20)),episodes=[str(i) for i in range(20)],alpha=.1,rank=19,bound=18)
        self.assertEqual(calibration_diagnostic(c)['bound'],18)
        c['bound']=19
        with self.assertRaises(ValueError):calibration_diagnostic(c)
