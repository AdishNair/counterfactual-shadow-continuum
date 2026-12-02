"""One prespecified temporal-transfer contrast; episode-clustered, advisory-only."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import statistics
from dataclasses import replace
import random

from experiments.action_transfer_analyze import (verify_raw,system,prepare,fit_calibration,gated,
    bootstrap,mean,threshold,uniform,evaluated,measurements,mirror_history,online_features)
from experiments.action_transfer_models import ErrorScale,context
from experiments.sumo_o5 import write,seal,sha
from csc.contracts import digest


def chronological(rows):
    groups=defaultdict(list)
    for r in rows:groups[r['episode_id']].append(r)
    for group in groups.values():
        if [r['epoch'] for r in group]!=[0,1,2]:raise ValueError('missing/duplicate/out-of-order episode windows')
        times=[r['state']['input_sequence_watermark'] for r in group]
        if times!=sorted(set(times)):raise ValueError('nonchronological observations')
    return rows


def errors(row,pred):
    p=row['production_action'];ep=pred[p]-row['reference'][p]
    return ep,{a:(pred[a]-row['reference'][a])-ep for a in pred if a!=p}


def placebo_group(row):
    return (row['production_action'],row['state']['signal_phase'],int(sum(context(row)[:2])))


def temporal_system(training,condition):
    sys=system(training,condition);pool=mirror_history(training,sys['predictor'],loo=True)
    groups=defaultdict(list)
    for row in training:
        if row['epoch']>0:groups[placebo_group(row)].append(row['row_id'])
    permuted=dict(pool);rng=random.Random(9841)
    for ids in groups.values():
        ids=sorted(ids);values=[pool[k] for k in ids];rng.shuffle(values)
        permuted.update(zip(ids,values))
    sys['permuted_pool']=permuted
    sys['scales']['placebo_mirror']=ErrorScale(training,sys['predictor'],mirrors=permuted)
    return sys


def prepared_data(rows,sys):
    previous={};history=defaultdict(list);data=[]
    for row in rows:
        eid=row['episode_id'];old=previous.get(eid,0.)
        candidates=sorted([r for r in sys['training'] if r['epoch']>0 and placebo_group(r)==placebo_group(row)],key=lambda r:r['row_id'])
        fake=0.
        if row['epoch']>0 and candidates:
            source=candidates[min(len(candidates)-1,int(uniform('placebo:'+row['row_id'])*len(candidates)))]
            fake=sys['permuted_pool'][source['row_id']]
        z=online_features(row,sys,old,fake,mean(history[eid]) or 0.)
        z['scales']['context_only']={a:sys['scales']['context_selector'].scale(row,a,0.)
                                    for a in z['predictions'] if a!=row['production_action']}
        data.append((row,z))
        # Only after decision features are fixed does this become next-window history.
        p=row['production_action'];previous[eid]=row['reference'][p]-z['predictions'][p]
        history[eid].append(abs(previous[eid]))
    return data


def reliability(prepared):
    groups=defaultdict(lambda:defaultdict(list));points=[]
    for row,z in prepared:
        ep,delta=errors(row,z['predictions'])
        for a,err in delta.items():
            target=abs(err)
            point=dict(episode_id=row['episode_id'],epoch=row['epoch'],row_id=row['row_id'],action=a,
                factual_error=ep,differential_error=err,target=target,past_mirror=z['past_mirror'],
                full=z['scales']['full'][a],no_mirror=z['scales']['no_mirror'][a],
                placebo=z['scales']['placebo_mirror'][a],no_distance=z['scales']['no_distance'][a],
                context_only=z['scales']['context_only'][a],mirror_only=.25+abs(z['past_mirror']))
            points.append(point)
            if row['epoch']==0:continue
            for method in ('full','no_mirror','placebo','no_distance','context_only','mirror_only'):
                groups[row['episode_id']][method].append(abs(point[method]-target))
    return {e:{m:mean(v) for m,v in x.items()} for e,x in groups.items()},points


def contrast(groups):
    expected={'common_low','common_high','action_low','action_high'}
    if set(groups)!=expected:raise ValueError('incomplete paired model settings')
    ids=sorted(groups['common_low'])
    if any(set(g)!=set(ids) for g in groups.values()):raise ValueError('unpaired episode denominators')
    increments={k:{e:g[e]['no_mirror']-g[e]['full'] for e in ids} for k,g in groups.items()}
    values=[mean([increments[k][e] for k in ('common_low','common_high')])-
            mean([increments[k][e] for k in ('action_low','action_high')]) for e in ids]
    return dict(independent_episodes=len(ids),paired_episode_values=values,effect_vehicles=mean(values),
        paired_episode_bootstrap_95=bootstrap(values),condition_incremental_mae={k:mean(list(v.values())) for k,v in increments.items()},
        condition_mae={k:{m:mean([g[e][m] for e in ids]) for m in g[ids[0]]} for k,g in groups.items()})


def association(points,lagged):
    groups=defaultdict(list)
    for p in points:
        if lagged and p['epoch']==0:continue
        groups[p['episode_id']].append((abs(p['past_mirror'] if lagged else p['factual_error']),p['target']))
    pairs=[(mean([x for x,y in ps]),mean([y for x,y in ps])) for ps in groups.values()]
    x,y=zip(*pairs)
    def corr(a,b):return statistics.correlation(a,b) if len(set(a))>1 and len(set(b))>1 else None
    def ranks(v):
        ordered=sorted(v)
        return [mean([i for i,w in enumerate(ordered) if w==z]) for z in v]
    return dict(independent_episodes=len(pairs),pearson=corr(x,y),spearman=corr(ranks(x),ranks(y)),
                retrospective_current_window=not lagged)


def advice_metrics(rows):
    r=measurements(rows);ids=sorted({x['episode_id'] for x in rows})
    gains=[mean([x['gain'] for x in rows if x['episode_id']==e]) for e in ids]
    return dict(r,strict_beneficial_per_all=sum(x['advised'] and x['gain']>0 for x in rows)/len(rows) if rows else None,
                independent_episodes=len(ids),net_utility_episode_bootstrap_95=bootstrap(gains))


def factor_checks(rows):
    values={}
    for condition in ('common_low','common_high','action_low','action_high'):
        es=[errors(r,r['predictions'][condition]) for r in rows]
        values[condition]=dict(factual_mae=mean([abs(e) for e,_ in es]),
            differential_mae=mean([abs(d) for _,ds in es for d in ds.values()]))
    common=values['common_high']['factual_mae']-values['common_low']['factual_mae']
    action=values['action_high']['differential_mae']-values['action_low']['differential_mae']
    invariant=all(r['predictions']['action_low']['KEEP']==r['predictions']['action_high']['KEEP'] for r in rows)
    varies=any(any(r['predictions']['action_low'][a]!=r['predictions']['action_high'][a] for a in r['reference'] if a!='KEEP') for r in rows)
    return dict(measured=values,common_factual_mae_increase=common,action_differential_mae_increase=action,
                keep_prediction_invariant=invariant,alternative_predictions_differ=varies,
                passed=common>.05 and action>.05 and invariant and varies)


def opportunity(rows):
    return dict(eligible=len(rows),strict_beneficial_opportunities=sum(max(r['reference'].values())>r['reference'][r['production_action']] for r in rows),
                production_policy_counts={p:sum(r['production_policy']==p for r in rows) for p in ('keep','queue')})


def analyze(raw,output):
    output.mkdir(parents=True,exist_ok=False);rows,f=verify_raw(raw);chronological(rows)
    write(output/'command.json',dict(module='experiments.factual_transfer_analyze',raw=str(raw.resolve()),
        raw_manifest_sha256=sha(raw/'manifest.json'),analyzer_sha256=sha(Path(__file__))))
    if f['status']=='development-only':
        allgroups={};points=[]
        for condition in f['conditions']:
            groups={}
            for eid in sorted({r['episode_id'] for r in rows}):
                training=[r for r in rows if r['episode_id']!=eid]
                g,ps=reliability(prepared_data([r for r in rows if r['episode_id']==eid],temporal_system(training,condition)))
                groups.update(g);points.extend(dict(condition=condition,**p) for p in ps)
            allgroups[condition]=groups
        c=contrast(allgroups);sd=statistics.stdev(c['paired_episode_values']);checks=factor_checks(rows)
        write(output/'development.json',dict(status='DEVELOPMENT',factor_gate_passed=checks['passed'],factor_checks=checks,
            primary_development_sd=sd,approximate_detectable_at_n32=2.8*sd/math.sqrt(32),primary_proxy=c,
            opportunity=opportunity(rows),limitation='8 outer leave-one-episode-out development units, exploratory precision estimate, not confirmation. Fixed factors are not searched if this gate fails.'))
        write(output/'reliability-points.json',points)
    else:
        training=[r for r in rows if r['split']=='train'];calrows=[r for r in rows if r['split']=='calibration']
        groups={s:{} for s in ('test','shift')};allpoints=[];advice={};curves={};calibrations={};violations={};associations={}
        selected=('full','no_mirror','no_distance','placebo_mirror','mirror_gate')
        for condition in f['conditions']:
            sys=temporal_system(training,condition);caldata=prepared_data(calrows,sys)
            cs={m:replace(fit_calibration(caldata,sys,m,digest(training)),population_id='factual-transfer-keep-queue-mixture-v1') for m in selected}
            calibrations[condition]={m:dict(bound=c.bound,rank=c.rank,episodes=c.episodes,scores=c.scores) for m,c in cs.items()}
            for split in ('test','shift'):
                cohort=[r for r in rows if r['split']==split];prepared=prepared_data(cohort,sys)
                g,points=reliability(prepared);groups[split][condition]=g
                allpoints.extend(dict(condition=condition,split=split,**p) for p in points)
                associations[condition+':'+split]=dict(current=association(points,False),lagged=association(points,True))
                violations[condition+':'+split]={}
                for method in selected:
                    hit={r['episode_id']:False for r in cohort};windows=actions=0
                    for row,z in prepared:
                        ep,ds=errors(row,z['predictions'])
                        flags=[cs[method].bound is None or d>cs[method].bound*z['scales'][method][a] for a,d in ds.items()]
                        actions+=sum(flags);windows+=any(flags);hit[row['episode_id']]|=any(flags)
                    violations[condition+':'+split][method]=dict(episodes=sum(hit.values()),episode_denominator=len(hit),windows=windows,
                        window_denominator=len(cohort),actions=actions,action_denominator=len(cohort)*4)
                outcomes=defaultdict(list);scorechoices=defaultdict(list)
                for row,z in prepared:
                    for method in selected:
                        c=gated(row,z,method,cs[method]);outcomes[method].append(evaluated(row,c))
                        scorechoices[method].append((row,c))
                    for method in ('context_selector','margin_selector'):
                        c=dict(action=z['best_alt'],score=z['scores'][method],advised=False)
                        scorechoices[method].append((row,c))
                        for cov in (.5,.8):
                            cut=threshold([(f['scores'][method],uniform(r['row_id'])) for r,f in caldata],cov)
                            choice=dict(c,advised=(c['score'],uniform(row['row_id']))>=cut)
                            outcomes[method+':cal'+str(cov)].append(evaluated(row,choice))
                    p=row['production_action'];a=max(row['reference'],key=row['reference'].get)
                    for method,c in dict(production_only=dict(action=p,score=0,advised=False),
                        oracle=dict(action=a,score=0,advised=a!=p),
                        always_advise=dict(action=z['best_alt'],score=0,advised=True)).items():outcomes[method].append(evaluated(row,c))
                advice[condition+':'+split]={m:dict(overall=advice_metrics(v),
                    by_production_policy={policy:advice_metrics([x for x in v if next(r for r in cohort if r['row_id']==x['row_id'])['production_policy']==policy]) for policy in ('keep','queue')}) for m,v in outcomes.items()}
                for method,choices in scorechoices.items():
                    ordered=sorted(choices,key=lambda rc:(rc[1]['score'],uniform(rc[0]['row_id'])),reverse=True)
                    curve=[]
                    for count in range(0,len(choices)+1):
                        accepted={r['row_id'] for r,c in ordered[:count]}
                        curve.append(dict(count=count,**measurements([evaluated(r,dict(c,advised=r['row_id'] in accepted)) for r,c in choices])))
                    curves[condition+':'+split+':'+method]=dict(diagnostic_only=True,points=curve,
                        aurc=mean([x['selective_regret'] for x in curve[1:]]))
        primary={s:contrast(g) for s,g in groups.items()};test=primary['test'];interval=test['paired_episode_bootstrap_95']
        # Factor checks and primary acceptance remain exactly as frozen.
        checks=factor_checks([r for r in rows if r['split']=='test'])
        report=dict(status='COMPLETE',primary=primary,confirmatory_factor_checks=checks,
            hypothesis_supported=checks['passed'] and test['effect_vehicles']>=.25 and interval[0]>0,
            opportunity={s:opportunity([r for r in rows if r['split']==s]) for s in ('train','calibration','test','shift')},
            limits=['One primary contrast. All settings paired within episode.','Risk-coverage rankings are retrospective diagnostics, not operational certificates.',
                    'A factual/differential association using the current window is retrospective and not a deployable feature.','No physical causal validity, new theorem or automatic promotion.'])
        monitor=json.loads((raw/'monitor.json').read_text())
        report['systems']=dict(native=json.loads((raw/'summary.json').read_text()),
            minimum_available_physical_bytes=min(r['available_memory_bytes'] for r in monitor),duration_s=monitor[-1]['elapsed_s'],
            worker_cpu_ms=sum(sum(r['worker_cpu_ms'].values()) for r in rows))
        write(output/'summary.json',report);write(output/'advice.json',advice);write(output/'risk-coverage.json',curves)
        write(output/'bound-violations.json',violations);write(output/'associations.json',associations)
        write(output/'calibrations.json',calibrations);write(output/'reliability-points.json',allpoints)
    seal(output,'passed',None);print(json.dumps(dict(status='passed',output=str(output))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();analyze(a.raw,a.output)
