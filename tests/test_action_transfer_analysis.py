from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from csc.contracts import digest
from experiments.action_transfer_analyze import (bootstrap,system,online_features,prepare,fit_calibration,gated)
from experiments.action_transfer_analyze import analyze
from experiments.sumo_o5 import write,seal
from tests import test_action_transfer_models


class AnalysisTests(unittest.TestCase):
    def training(self):
        return test_action_transfer_models.ModelTests().rows()

    def row(self,episode='evaluation',epoch=0):
        row=deepcopy(self.training()[0]);row.update(episode_id=episode,epoch=epoch,row_id=f'{episode}:{epoch}',
                                                   anchor={'snapshot_id':digest(episode)})
        return row

    def test_current_reference_and_scenario_cannot_change_online_features(self):
        model=system(self.training(),'c');row=self.row()
        original=online_features(row,model,1.,2.,1.)
        row['reference']={'KEEP':1e9,'SWITCH_NOW':-1e9};row['split']='forbidden-label';row['scenario']='future'
        self.assertEqual(online_features(row,model,1.,2.,1.),original)

    def test_calibration_counts_episodes_and_missing_finite_bound(self):
        model=system(self.training(),'c')
        rows=[self.row('cal-'+str(i),j) for i in range(4) for j in range(3)]
        data=prepare(rows,model)
        cal=fit_calibration(data,model,'full',digest('source'))
        self.assertEqual(len(cal.episodes),4);self.assertIsNone(cal.bound)
        result=gated(*data[0],'full',cal)
        self.assertEqual(result['certificate']['decision'],'ABSTAIN')
        self.assertEqual(bootstrap([0.]*24),[0.,0.])

    def test_end_to_end_analysis_preserves_independent_unit_and_zero_contrast(self):
        # Synthetic data verifies analysis plumbing only, never SUMO validity.
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)/'raw';raw.mkdir();rows=[];episodes=[]
            for split,count in [('train',6),('calibration',9),('test',3),('shift',3)]:
                for i in range(count):
                    episode=f'{split}-{i:02d}';episodes.append({'episode_id':episode})
                    for epoch in range(3):
                        row=self.row(episode,epoch);row['split']=split;rows.append(row)
            write(raw/'dataset.json',rows)
            write(raw/'frozen.json',dict(status='preregistered-confirmatory',episodes=episodes,windows_per_episode=3,conditions={'c':None}))
            seal(raw,'passed');output=Path(directory)/'analysis';analyze(raw,output)
            result=json.loads((output/'summary.json').read_text())
            self.assertEqual(result['pooled_primary']['test']['independent_episodes'],3)
            self.assertEqual(result['matched_50_diagnostic']['paired_episode_bootstrap_95'],[0.,0.])
            self.assertFalse(result['positive_method_established'])


if __name__=='__main__':unittest.main()
