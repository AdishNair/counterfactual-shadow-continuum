"""Small development-only nearest-neighbor models and fixed selective scores."""
import math
import random

from csc.sumo_interventions import action_distance


def context(row):
    s=row['state']
    return (s['queue_ns']/30,s['queue_ew']/30,s['recent_arrivals'][0],s['recent_arrivals'][1],
            s['phase_elapsed']/40,s['policy_context']['pending_at_capture']/30,
            float(s['signal_phase']=='NS_GREEN'))


def distance(x,y):
    return sum((a-b)**2 for a,b in zip(x,y))


def nearest(rows,features,point,k=5):
    return sorted(rows,key=lambda r:(distance(features(r),point),r['episode_id'],r['epoch']))[:k]


class ResidualPredictor:
    """Per-action correction to the same analytical predictor for every selector."""
    def __init__(self, training, condition):
        self.training,self.condition=tuple(training),condition
        if not self.training:raise ValueError('empty predictor training episodes')

    def predict(self,row,exclude_episode=None,subset=None):
        pool=[r for r in (self.training if subset is None else subset) if r['episode_id']!=exclude_episode]
        near=nearest(pool,context,context(row))
        if not near:raise ValueError('no independent training neighbors')
        raw=row['predictions'][self.condition]
        return {a:raw[a]+sum(r['reference'][a]-r['predictions'][self.condition][a] for r in near)/len(near) for a in raw}

    def disagreement(self,row):
        values=[]
        for i in range(5):
            rng=random.Random(8101+i)
            ids=sorted({r['episode_id'] for r in self.training});chosen=set(rng.sample(ids,max(2,len(ids)*3//4)))
            values.append(self.predict(row,subset=[r for r in self.training if r['episode_id'] in chosen]))
        a=max((a for a in values[0] if a!=row['production_action']),key=lambda a:sum(v[a] for v in values))
        deltas=[v[a]-v[row['production_action']] for v in values]
        mean=sum(deltas)/len(deltas)
        return math.sqrt(sum((v-mean)**2 for v in deltas)/len(deltas))


def transfer_features(row,action,mirror,*,use_distance=True,use_mirror=True):
    s=row['state'];features=list(context(row))
    if use_distance:
        features.append(action_distance(action,row['production_action'],s['signal_phase'],s['phase_elapsed'],40))
    if use_mirror:features.append(abs(mirror)/10)
    return tuple(features)


class ErrorScale:
    """Training-only LOO residual regression; scale is not itself a confidence bound."""
    def __init__(self,training,predictor,*,use_distance=True,use_mirror=True,mirrors=None):
        self.use_distance,self.use_mirror=use_distance,use_mirror
        self.examples=[]
        previous={}
        for row in training:
            pred=predictor.predict(row,exclude_episode=row['episode_id'])
            old=previous.get(row['episode_id']);mirror=0. if old is None else old
            if mirrors is not None:mirror=mirrors[row['row_id']]
            p=row['production_action']
            for a in pred:
                if a==p:continue
                score=(pred[a]-pred[p])-(row['reference'][a]-row['reference'][p])
                x=transfer_features(row,a,mirror,use_distance=use_distance,use_mirror=use_mirror)
                self.examples.append((x,abs(score),row['episode_id']))
            previous[row['episode_id']]=row['reference'][p]-pred[p]

    def scale(self,row,action,mirror):
        x=transfer_features(row,action,mirror,use_distance=self.use_distance,use_mirror=self.use_mirror)
        near=sorted(self.examples,key=lambda v:(distance(x,v[0]),v[2]))[:5]
        return max(.25,sum(v[1] for v in near)/len(near))
