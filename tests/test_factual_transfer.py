from copy import deepcopy
import unittest
from experiments.factual_transfer_analyze import chronological,errors,contrast,temporal_system,prepared_data
from experiments.action_transfer_analyze import system,online_features
from tests.test_action_transfer_models import ModelTests


class FactualTransferTests(unittest.TestCase):
    def test_differential_sign(self):
        row=dict(production_action='p',reference={'p':2,'a':4})
        ep,ds=errors(row,{'p':3,'a':8})
        self.assertEqual(ep,1);self.assertEqual(ds['a'],3)

    def test_only_prior_completed_observations_and_permitted_context(self):
        training=ModelTests().rows();sys=system(training,'c');row=deepcopy(training[0])
        original=online_features(row,sys,1.,2.,1.)
        row.update(reference={'KEEP':1e6,'SWITCH_NOW':-1e6},seed=99999,split='test',error_family='future')
        self.assertEqual(online_features(row,sys,1.,2.,1.),original)

    def test_chronological_feature_projection_blind_to_current_reference(self):
        training=ModelTests().rows();sys=temporal_system(training,'c');row=deepcopy(training[0])
        row.update(episode_id='test',row_id='test:0')
        original=prepared_data([row],sys)[0][1]
        row['reference']={a:1e5 for a in row['reference']}
        self.assertEqual(prepared_data([row],sys)[0][1],original)
        self.assertTrue(set(sys['permuted_pool'])=={r['row_id'] for r in training})

    def test_chronology_and_episode_accounting(self):
        rows=[dict(episode_id='e',epoch=i,state={'input_sequence_watermark':100+40*i}) for i in range(3)]
        chronological(rows)
        with self.assertRaises(ValueError):chronological(rows[::-1])
        groups={c:{str(e):dict(full=1,no_mirror=2 if c.startswith('common') else 1,placebo=1,no_distance=1) for e in range(3)}
                for c in ('common_low','common_high','action_low','action_high')}
        r=contrast(groups)
        self.assertEqual(r['effect_vehicles'],1);self.assertEqual(r['independent_episodes'],3)
        self.assertEqual(r['paired_episode_bootstrap_95'],[1.,1.])
        del groups['action_low']['0']
        with self.assertRaises(ValueError):contrast(groups)
