"""Deterministic episode-level analysis; test references never become gate features."""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import random
import shutil
import statistics
import time

from csc.advice import AdviceEvidence,EpisodeResiduals,PastMirror,Prediction,advise,calibrate
from csc.contracts import digest
from experiments.action_transfer_models import ResidualPredictor,ErrorScale,context
from experiments.sumo_o5 import sha,write,seal

GATED=('full','no_distance','no_mirror','unit_quantile','mirror_gate','placebo_mirror')
SELECTORS=('context_selector','margin_selector','ensemble_selector','historical_selector','random_selector')
METHODS=GATED+SELECTORS+('always_advise','oracle')


def uniform(key):
    return int(hashlib.sha256(key.encode()).hexdigest()[:13],16)/16**13


def mean(values):
    return statistics.mean(values) if values else None


def bootstrap(values,seed=1981):
    if len(values)<2:return None
    rng=random.Random(seed);n=len(values)
    draws=sorted(sum(values[rng.randrange(n)] for _ in range(n))/n for _ in range(5000))
    return [draws[124],draws[4874]]


def verify_raw(raw):
    m=json.loads((raw/'manifest.json').read_text(encoding='utf-8'))
    if m['status']!='passed':raise ValueError('partial/failed collection cannot supply confirmatory analysis')
    for name,h in m['sha256'].items():
        if sha(raw/name)!=h:raise ValueError('raw artifact hash mismatch: '+name)
    rows=json.loads((raw/'dataset.json').read_text(encoding='utf-8'))
    f=json.loads((raw/'frozen.json').read_text(encoding='utf-8'))
    if len(rows)!=len(f['episodes'])*f['windows_per_episode'] or len({r['row_id'] for r in rows})!=len(rows):
        raise ValueError('requested epoch denominator is incomplete/duplicated')
    return rows,f


def mirror_history(rows,predictor,loo=False):
    previous={};result={}
    for row in rows:
        result[row['row_id']]=previous.get(row['episode_id'],0.)
        pred=predictor.predict(row,exclude_episode=row['episode_id'] if loo else None)
        p=row['production_action'];previous[row['episode_id']]=row['reference'][p]-pred[p]
    return result


def placebo(rows,mirrors,training,pool):
    result={}
    for row in rows:
        if row['epoch']==0:result[row['row_id']]=0.;continue
        group=int(sum(context(row)[:2]))
        candidates=[r for r in training if r['epoch']>0 and int(sum(context(r)[:2]))==group]
        if not candidates:candidates=[r for r in training if r['epoch']>0]
        if not candidates:result[row['row_id']]=0.;continue
        candidates=sorted(candidates,key=lambda r:r['row_id'])
        selected=candidates[min(len(candidates)-1,int(uniform('placebo:'+row['row_id'])*len(candidates)))]
        result[row['row_id']]=pool[selected['row_id']]
    return result


def system(training,condition):
    predictor=ResidualPredictor(training,condition);history=mirror_history(training,predictor,loo=True)
    fake=placebo(training,history,training,history)
    scales={'full':ErrorScale(training,predictor),'no_distance':ErrorScale(training,predictor,use_distance=False),
            'no_mirror':ErrorScale(training,predictor,use_mirror=False),
            'placebo_mirror':ErrorScale(training,predictor,mirrors=fake),
            'context_selector':ErrorScale(training,predictor,use_distance=False,use_mirror=False)}
    return dict(predictor=predictor,scales=scales,training=training,training_mirrors=history,
                model_id=digest(dict(training=training,condition=condition,version='residual-knn-k5-v1')))


def online_features(row,sys,mirror,placebo_mirror,past_mean):
    """Current row.reference/split/scenario fields are never inspected here."""
    pred=sys['predictor'].predict(row);p=row['production_action']
    alt=[a for a in pred if a!=p];best=max(alt,key=lambda a:pred[a]);delta=pred[best]-pred[p]
    ordered=sorted(pred.values(),reverse=True)
    scales={}
    for name in GATED:
        scales[name]={}
        for a in alt:
            if name=='unit_quantile':v=1.
            elif name=='mirror_gate':v=.25+abs(mirror)
            else:v=sys['scales'][name].scale(row,a,placebo_mirror if name=='placebo_mirror' else mirror)
            scales[name][a]=v
    return dict(predictions=pred,scales=scales,best_alt=best,
        scores=dict(context_selector=delta/sys['scales']['context_selector'].scale(row,best,0),
            margin_selector=(ordered[0]-ordered[1])*(1 if pred[best]>=pred[p] else -1),
            ensemble_selector=delta/(.25+sys['predictor'].disagreement(row)),
            historical_selector=delta/(.25+past_mean),random_selector=uniform('random:'+row['row_id'])),
        past_mirror=mirror,placebo_mirror=placebo_mirror)


def prepare(rows,sys):
    mirrors=mirror_history(rows,sys['predictor'])
    fake=placebo(rows,mirrors,sys['training'],sys['training_mirrors']);hist={};prepared=[]
    for row in rows:
        previous=hist.get(row['episode_id'],[])
        f=online_features(row,sys,mirrors[row['row_id']],fake[row['row_id']],mean(previous) or 0.)
        prepared.append((row,f))
        p=row['production_action'];hist.setdefault(row['episode_id'],[]).append(abs(row['reference'][p]-f['predictions'][p]))
    return prepared


def fit_calibration(prepared,sys,method,source_hash):
    groups={}
    for row,f in prepared:
        p=row['production_action'];pred=f['predictions']
        residuals=[((pred[a]-pred[p])-(row['reference'][a]-row['reference'][p]))/f['scales'][method][a]
                   for a in pred if a!=p]
        groups.setdefault(row['episode_id'],[]).extend(residuals)
    return calibrate([EpisodeResiduals(e,i+1,tuple(v)) for i,(e,v) in enumerate(groups.items())],
        model_id=sys['model_id'],utility_id='negative-queue-plus-pending-v1',action_contract_id='sumo-j1-interventions-v2:H40',
        population_id='study-demand-law-v1',alpha=.1,fitted_at=100,source_hash=source_hash,
        scale_id='unit-scale-v1' if method=='unit_quantile' else method+'-trained-scale-v1')


def gated(row,f,method,c):
    pred=f['predictions'];p=row['production_action'];now=1000+row['epoch']*100
    e=AdviceEvidence(decision_id=row['row_id'],anchor_hash=row['anchor']['snapshot_id'],anchored_at=now,
        advice_at=now+1,expires_at=now+2,production_action=p,requested_actions=tuple(pred),model_id=c.model_id,
        utility_id=c.utility_id,action_contract_id=c.action_contract_id,population_id=c.population_id,scale_id=c.scale_id,
        past_mirrors=() if row['epoch']==0 else (PastMirror(row['episode_id']+':'+str(row['epoch']-1),now-60,now-59,f['past_mirror']),),
        predictions=tuple(Prediction(row['row_id']+':'+a,a,'MIRROR' if a==p else 'SHADOW',u,
            row['anchor']['snapshot_id'],c.model_id,c.utility_id,now+.5,'REPORTED','ESTIMATED',True,
            digest(dict(action=a,utility=u,model=c.model_id)),1. if a==p else f['scales'][method][a]) for a,u in pred.items()))
    result=advise(e,c)
    candidates=result['candidates']
    top=max(candidates,key=lambda v:v['lower_advantage']) if candidates else None
    return dict(action=top['action'] if top else f['best_alt'],score=top['lower_advantage'] if top else -1e100,
                advised=result['decision']=='ADVISE',certificate=result,online_evidence=asdict(e))


def threshold(scores,coverage):
    ordered=sorted(scores,reverse=True)
    n=min(len(ordered),max(0,math.ceil(len(ordered)*coverage)))
    return ordered[n-1] if n else (1e101,1.)


def measurements(rows):
    n=len(rows);advised=[r for r in rows if r['advised']]
    return dict(requested_decisions=n,advised=len(advised),coverage=len(advised)/n if n else 0,
        net_utility_vs_production=mean([r['gain'] for r in rows]),harmful_per_all=sum(r['harm'] for r in rows)/n if n else 0,
        harmful_per_advised=sum(r['harm'] for r in rows)/len(advised) if advised else None,
        selective_regret=mean([r['regret'] for r in advised]),policy_regret=mean([r['regret'] for r in rows]))


def evaluated(row,choice):
    p=row['production_action'];advised=choice['advised'];action=choice['action'] if advised else p
    reference=row['reference'];gain=reference[action]-reference[p]
    return dict(row_id=row['row_id'],episode_id=row['episode_id'],epoch=row['epoch'],split=row['split'],
        action=choice['action'],advised=advised,score=choice['score'],gain=gain,harm=int(advised and gain<0),
        regret=max(reference.values())-reference[action],reference_advantage=reference[choice['action']]-reference[p],
        alternative_regret=max(reference.values())-reference[choice['action']])


def ranked_gain(rows,coverage=.5):
    ordered=sorted(rows,key=lambda r:(r['score'],uniform(r['row_id'])),reverse=True)
    k=math.ceil(coverage*len(rows))
    return sum(r['reference_advantage'] for r in ordered[:k])/len(rows)


def matched_bootstrap(conditions):
    """Resample entire episodes, then recompute the diagnostic ranking thresholds."""
    ids=sorted({r['episode_id'] for full,base in conditions.values() for r in full});rng=random.Random(1981)
    groups={name:({e:[r for r in full if r['episode_id']==e] for e in ids},
                  {e:[r for r in base if r['episode_id']==e] for e in ids}) for name,(full,base) in conditions.items()}
    observed=mean([ranked_gain(full)-ranked_gain(base) for full,base in conditions.values()]);draws=[]
    for _ in range(5000):
        sampled=[ids[rng.randrange(len(ids))] for _ in ids]
        draws.append(mean([ranked_gain([r for e in sampled for r in full[e]])-
                           ranked_gain([r for e in sampled for r in base[e]]) for full,base in groups.values()]))
    draws.sort()
    return dict(independent_episodes=len(ids),full_minus_baseline=observed,paired_episode_bootstrap_95=[draws[124],draws[4874]],
                diagnostic_only=True,coverage=.5,threshold_recomputed_within_bootstrap=True)


def episode_gains(rows):
    groups={}
    for r in rows:groups.setdefault(r['episode_id'],[]).append(r['gain'])
    return {e:mean(v) for e,v in groups.items()}


def analyze(raw,output):
    raw=raw.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    status='failed';failure=None
    try:
        rows,frozen=verify_raw(raw)
        # Analysis source identity is independent of raw immutable collection.
        root=Path(__file__).resolve().parents[1]
        sources=list((root/'csc').glob('*.py'))+[Path(__file__),root/'experiments/action_transfer_models.py',root/'experiments/sumo_o5.py']
        for source in sources:
            target=output/'source'/source.relative_to(root);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
        write(output/'command.json',dict(argv=['python','-m','experiments.action_transfer_analyze','--raw',str(raw),'--output',str(output)],
            raw_manifest_sha256=sha(raw/'manifest.json'),source_sha256={p.relative_to(root).as_posix():sha(p) for p in sources}))
        if frozen['status']=='development-pilot':
            report={}
            for condition in frozen['conditions']:
                clusters={}
                for row in rows:
                    pred=row['predictions'][condition];p=row['production_action'];a=max((a for a in pred if a!=p),key=lambda a:pred[a])
                    error=(pred[a]-pred[p])-(row['reference'][a]-row['reference'][p])
                    clusters.setdefault(row['episode_id'],[]).append(error)
                values=[mean(v) for v in clusters.values()];sd=statistics.stdev(values)
                report[condition]=dict(independent_episodes=len(values),optimism_mean=mean(values),episode_sd=sd,
                    approximate_detectable_proxy_at_n24=2.8*sd/math.sqrt(24))
            write(output/'summary.json',dict(status='development-only',episodes=len({r['episode_id'] for r in rows}),
                windows=len(rows),conditions=report,
                limitation='Pilot variance is a differential-error proxy, not an observed paired-selector effect or confirmatory power calculation. Main target remains a finite feasibility study.'))
        else:
            training=[r for r in rows if r['split']=='train'];calrows=[r for r in rows if r['split']=='calibration']
            all_results={};summary={};primary={};models={};decisions=[];curves=[];matched={}
            for condition in frozen['conditions']:
                sys=system(training,condition);caldata=prepare(calrows,sys)
                cs={m:fit_calibration(caldata,sys,m,digest(training)) for m in GATED}
                models[condition]=dict(model_id=sys['model_id'],training_episode_ids=sorted({r['episode_id'] for r in training}),
                    calibrations={m:asdict(c) for m,c in cs.items()})
                calchoices={m:[gated(r,z,m,cs[m]) for r,z in caldata] for m in GATED}
                target=mean([float(c['advised']) for c in calchoices['full']])
                thresholds={m:threshold([(z['scores'][m],uniform(r['row_id'])) for r,z in caldata],target) for m in SELECTORS}
                thresholds_coverage={str(cov):{m:threshold([(z['scores'][m],uniform(r['row_id'])) for r,z in caldata],cov) for m in SELECTORS} for cov in (.5,.8)}
                baseline_cal={}
                for m in GATED[1:]+SELECTORS:
                    choices=calchoices[m] if m in GATED else [dict(action=z['best_alt'],score=z['scores'][m],
                        advised=(z['scores'][m],uniform(r['row_id']))>=thresholds[m]) for r,z in caldata]
                    baseline_cal[m]=measurements([evaluated(r,c) for (r,z),c in zip(caldata,choices)])
                # Gated ablations have fixed risk settings; coverage differences stay explicit.
                baseline=max(SELECTORS,key=lambda m:baseline_cal[m]['net_utility_vs_production'])
                summary[condition]=dict(calibration_target_coverage=target,selected_baseline=baseline,
                    baseline_calibration=baseline_cal,online_thresholds=thresholds,coverage_thresholds=thresholds_coverage)
                for split in ('test','shift'):
                    prepared=prepare([r for r in rows if r['split']==split],sys);results={m:[] for m in METHODS}
                    for row,z in prepared:
                        for method in METHODS:
                            if method in GATED:
                                choice=gated(row,z,method,cs[method]);decisions.append(dict(condition=condition,method=method,
                                    row_id=row['row_id'],evidence=choice.pop('online_evidence'),certificate=choice.pop('certificate')))
                            elif method=='oracle':
                                a=max(row['reference'],key=row['reference'].get)
                                choice=dict(action=a,score=row['reference'][a]-row['reference'][row['production_action']],advised=a!=row['production_action'])
                            else:
                                score=1e100 if method=='always_advise' else z['scores'][method]
                                choice=dict(action=z['best_alt'],score=score,advised=method=='always_advise' or (score,uniform(row['row_id']))>=thresholds[method])
                            results[method].append(evaluated(row,choice))
                    summary[condition][split]={m:measurements(v) for m,v in results.items()}
                    fixed={}
                    for cov in (.5,.8):
                        full_threshold=threshold([(v['score'],uniform(r['row_id'])) for (r,z),v in zip(caldata,calchoices['full'])],cov)
                        fixed[str(cov)]={}
                        for method in ('full',)+SELECTORS:
                            choices=[]
                            for (r,z),existing in zip(prepared,results[method]):
                                limit=full_threshold if method=='full' else thresholds_coverage[str(cov)][method]
                                advised=(existing['score'],uniform(r['row_id']))>=limit
                                if method=='full':advised=advised and existing['score']>0
                                choices.append(evaluated(r,dict(action=existing['action'],score=existing['score'],advised=advised)))
                            fixed[str(cov)][method]=measurements(choices)
                    summary[condition][split]['fixed_calibration_coverage_targets']=fixed
                    for method in GATED:
                        selected=[d for d in decisions if d['condition']==condition and d['method']==method and
                                  d['row_id'].split(':')[0].startswith(split+'-')]
                        violations={};candidate_count=0;violation_count=0
                        lookup={r['row_id']:r for r,z in prepared}
                        for decision in selected:
                            row=lookup[decision['row_id']];bad=False
                            for candidate in decision['certificate']['candidates']:
                                a=candidate['action'];p=row['production_action']
                                violation=candidate['predicted_advantage']-(row['reference'][a]-row['reference'][p])>candidate['bound']
                                candidate_count+=1;violation_count+=int(violation);bad=bad or violation
                            violations[row['episode_id']]=violations.get(row['episode_id'],False) or bad
                        summary[condition][split][method]['bound_violations']=dict(candidates=candidate_count,
                            violated_candidates=violation_count,episodes=len(violations),violated_episodes=sum(violations.values()))
                    full=episode_gains(results['full']);base=episode_gains(results[baseline]);diff=[full[e]-base[e] for e in sorted(full)]
                    summary[condition][split]['primary_contrast']=dict(baseline=baseline,independent_episodes=len(diff),
                        full_minus_baseline=mean(diff),whole_episode_bootstrap_95=bootstrap(diff),coverage_matched_exactly=False)
                    primary.setdefault(split,{}).update({condition+':'+e:v for e,v in zip(sorted(full),diff)})
                    all_results[condition+':'+split]=results
                    if split=='test':matched[condition]=(results['full'],results[baseline])
                    # Offline ranking diagnostics use only online scores; thresholds are retrospective.
                    for method,rs in results.items():
                        if method=='oracle':continue
                        ordered=sorted(rs,key=lambda r:(r['score'],uniform(r['row_id'])),reverse=True)
                        risks_curve=[];coverage_points={}
                        for k in range(1,len(ordered)+1):
                            kept=ordered[:k];risks=[max(0,-r['reference_advantage']) for r in kept]
                            risks_curve.append(mean(risks))
                            curves.append(dict(condition=condition,split=split,method=method,coverage=k/len(ordered),
                                risk=mean(risks),harm_rate=mean([float(r['reference_advantage']<0) for r in kept]),
                                selective_regret=mean([r['alternative_regret'] for r in kept]),
                                diagnostic_only=True,positive_certificate_required=False))
                        for cov in (.5,.8,1.):
                            k=math.ceil(cov*len(ordered));kept=ordered[:k]
                            coverage_points[str(cov)]=dict(advised=k,requested=len(ordered),actual_coverage=k/len(ordered),
                                policy_net_gain=sum(r['reference_advantage'] for r in kept)/len(ordered),
                                harmful_per_advised=mean([float(r['reference_advantage']<0) for r in kept]),
                                selective_regret=mean([r['alternative_regret'] for r in kept]),
                                all_full_certificates_positive=all(r['score']>0 for r in kept) if method in GATED else None)
                        summary[condition][split][method]['ranking_diagnostics']=dict(aurc=mean(risks_curve),
                            diagnostic_only=True,matched_count_points=coverage_points)
                # Report action-aware learned versus raw model quality without changing predictors per selector.
                for split in ('test','shift'):
                    data=[r for r in rows if r['split']==split]
                    summary[condition][split]['prediction_mae']=dict(
                        analytical=mean([abs(r['predictions'][condition][a]-u) for r in data for a,u in r['reference'].items()]),
                        learned=mean([abs(sys['predictor'].predict(r)[a]-u) for r in data for a,u in r['reference'].items()]))
            pooled={}
            for split,values in primary.items():
                groups={}
                for key,value in values.items():groups.setdefault(key.split(':',1)[1],[]).append(value)
                differences=[mean(v) for v in groups.values()]
                pooled[split]=dict(independent_episodes=len(groups),full_minus_calibration_selected_baseline=mean(differences),
                                   paired_episode_bootstrap_95=bootstrap(differences))
            testcoverage=mean([summary[c]['test']['full']['coverage'] for c in frozen['conditions']])
            interval=pooled['test']['paired_episode_bootstrap_95']
            positive=bool(interval and interval[0]>0 and pooled['test']['full_minus_calibration_selected_baseline']>=1 and testcoverage>=.5)
            matched_result=matched_bootstrap(matched)
            full_positive=all(summary[c]['test']['full']['ranking_diagnostics']['matched_count_points']['0.5']['all_full_certificates_positive'] for c in frozen['conditions'])
            method_supported=positive and full_positive and matched_result['paired_episode_bootstrap_95'][0]>0
            write(output/'calibration-artifacts.json',models);write(output/'decisions.json',decisions)
            write(output/'outcomes.json',all_results);write(output/'risk-coverage.json',curves)
            write(output/'summary.json',dict(status='analyzed',conditions=summary,pooled_primary=pooled,
                certificate_test_coverage=testcoverage,necessary_positive_checks_pass=positive,
                matched_50_diagnostic=matched_result,all_condition_positive_certificates_at_50=full_positive,
                positive_method_established=method_supported,
                limitations=['Online fixed-threshold coverages may differ; primary contrast alone does not establish matched-coverage superiority.',
                    'Exact ranked risk-coverage curves are retrospective diagnostics; negative-bound decisions never count as certified online advice.',
                    'Placebo draws past residuals from training contexts, never future test episodes.',
                    'Calibration is simulator-labeled, not learned from production-only feedback; shifts have no coverage guarantee.',
                    'Strong predictor means the development-trained action-aware comparator; improvement over analytical prediction must be measured.']))
        status='passed'
    except Exception as exc:
        failure=dict(type=type(exc).__name__,message=str(exc));raise
    finally:seal(output,status,failure)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();analyze(a.raw,a.output)
