"""Exploratory diagnosis of immutable action-transfer evidence; never changes a gate."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import shutil
import statistics

from experiments.action_transfer_analyze import system, prepare
from experiments.sumo_o5 import sha, write, seal


def distribution(values):
    values=sorted(values)
    if not values:return None
    return dict(n=len(values),min=values[0],p25=values[round((len(values)-1)*.25)],
                median=statistics.median(values),p75=values[round((len(values)-1)*.75)],
                p95=values[round((len(values)-1)*.95)],max=values[-1],mean=statistics.mean(values))


def opportunity(rows):
    advantages=[max(u for a,u in r['reference'].items() if a!=r['production_action'])-
                r['reference'][r['production_action']] for r in rows]
    return dict(windows=len(rows),episodes=len({r['episode_id'] for r in rows}),
                beneficial=sum(v>0 for v in advantages),neutral=sum(v==0 for v in advantages),
                best_alternative_advantage=distribution(advantages))


def prediction_diagnostic(rows,predictions):
    deltas=[];errors=[];positive=harm=ranking=0;advantages=[];absolute=[];factual=[]
    for row in rows:
        pred=predictions[row['row_id']];p=row['production_action'];ref=row['reference']
        a=max((a for a in pred if a!=p),key=pred.get)
        d=pred[a]-pred[p];positive+=d>0;harm+=d>0 and ref[a]<ref[p]
        ranking+=max(pred,key=pred.get) not in [a for a in ref if ref[a]==max(ref.values())]
        advantages.append(d);factual.append(pred[p]-ref[p])
        for a in pred:
            absolute.append(abs(pred[a]-ref[a]))
            if a!=p:
                delta=pred[a]-pred[p];truth=ref[a]-ref[p]
                deltas.append(delta);errors.append(delta-truth)
    return dict(windows=len(rows),positive_top_alternative=positive,harmful_positive_top_alternative=harm,
                incorrect_top_action=ranking,top_predicted_advantage=distribution(advantages),
                all_action_mae=statistics.mean(absolute),factual_error=distribution(factual),
                differential_error=distribution(errors),differential_mae=statistics.mean(map(abs,errors)))


def calibration_diagnostic(c):
    scores=sorted(zip(c['scores'],c['episodes']),reverse=True)
    rank=math.ceil((len(scores)+1)*(1-c['alpha'])-1e-12)
    expected=None if rank>len(scores) else max(0.,sorted(c['scores'])[rank-1])
    if rank!=c['rank'] or expected!=c['bound']:raise ValueError('archived finite-sample quantile inconsistent')
    # Influence diagnostics are not substitute calibrations or tuned thresholds.
    without_top_two=sorted(c['scores'])[:-2]
    new_rank=math.ceil((len(without_top_two)+1)*(1-c['alpha'])-1e-12)
    return dict(independent_episodes=len(scores),rank=rank,bound=c['bound'],
                top_three=[dict(score=s,episode=e) for s,e in scores[:3]],score_distribution=distribution(c['scores']),
                hypothetical_remove_top_two_bound=without_top_two[new_rank-1] if new_rank<=len(without_top_two) else None,
                influence_only=True)


def diagnose(raw,analysis,output):
    output.mkdir(parents=True,exist_ok=False)
    rm=json.loads((raw/'manifest.json').read_text())
    if rm['status']!='passed':raise ValueError('raw collection incomplete')
    for n in ('dataset.json','frozen.json'):
        if sha(raw/n)!=rm['sha256'][n]:raise ValueError('raw input mismatch: '+n)
    rows=json.loads((raw/'dataset.json').read_text());f=json.loads((raw/'frozen.json').read_text())
    if len(rows)!=len(f['episodes'])*f['windows_per_episode']:raise ValueError('incomplete denominator')
    am=json.loads((analysis/'manifest.json').read_text())
    if am['status']!='passed':raise ValueError('analysis incomplete')
    for n,h in am['sha256'].items():
        if sha(analysis/n)!=h:raise ValueError('analysis artifact mismatch: '+n)
    decisions=json.loads((analysis/'decisions.json').read_text())
    cs=json.loads((analysis/'calibration-artifacts.json').read_text())
    summary=json.loads((analysis/'summary.json').read_text())
    sources=[Path('experiments/action_transfer_diagnose.py'),Path('experiments/action_transfer_analyze.py'),Path('experiments/action_transfer_models.py'),Path('csc/advice.py')]
    for p in sources:
        dest=output/'source'/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
    report=dict(status='EXPLORATORY',question='Why did the frozen certificate abstain?',
        raw_manifest_sha256=sha(raw/'manifest.json'),analysis_manifest_sha256=sha(analysis/'manifest.json'),
        source_sha256={str(p):sha(p) for p in sources},horizon_s=f['horizon_s'],opportunity={},conditions={})
    for split in ('train','calibration','test','shift'):
        cohort=[r for r in rows if r['split']==split];groups={}
        for r in cohort:
            key=f"{r['production_action']}:epoch{r['epoch']}"
            groups.setdefault(key,[]).append(r)
        report['opportunity'][split]=dict(overall=opportunity(cohort),by_production_and_epoch={k:opportunity(v) for k,v in groups.items()},
            by_action={a:dict(eligible=sum(r['production_action']!=a for r in cohort),
                beneficial=sum(r['production_action']!=a and r['reference'][a]>r['reference'][r['production_action']] for r in cohort)) for a in f['actions']})
    training=[r for r in rows if r['split']=='train']
    for condition in f['conditions']:
        sys=system(training,condition);condition_report={}
        for split in ('calibration','test','shift'):
            cohort=[r for r in rows if r['split']==split];prepared=prepare(cohort,sys)
            learned={r['row_id']:z['predictions'] for r,z in prepared}
            item=dict(analytical=prediction_diagnostic(cohort,{r['row_id']:r['predictions'][condition] for r in cohort}),
                learned=prediction_diagnostic(cohort,learned))
            if split!='calibration':
                subset=[d for d in decisions if d['condition']==condition and d['method']=='full' and d['row_id'] in learned]
                candidates=[c for d in subset for c in d['certificate']['candidates']]
                positives=[c for c in candidates if c['predicted_advantage']>0]
                item['gate']=dict(valid_windows=sum(d['certificate']['evidence_valid'] for d in subset),
                    advised=sum(d['certificate']['decision']=='ADVISE' for d in subset),
                    reasons=dict(Counter(x for d in subset for x in d['certificate']['reasons'])),
                    positive_candidates=len(positives),positive_blocked=sum(not c['passes'] for c in positives),
                    bound=distribution([c['bound'] for c in candidates]),positive_advantage=distribution([c['predicted_advantage'] for c in positives]),
                    shortfall=distribution([c['bound']-c['predicted_advantage'] for c in positives]))
            condition_report[split]=item
        condition_report['calibration']|=dict(
            gate_quantiles={m:calibration_diagnostic(c) for m,c in cs[condition]['calibrations'].items()},
            target_coverage=summary['conditions'][condition]['calibration_target_coverage'],
            selector_thresholds=summary['conditions'][condition]['online_thresholds'])
        report['conditions'][condition]=condition_report
    report['interpretation']=dict(primary='Finite episode-max uncertainty exceeds every positive held-out advantage; all evidence is valid. Comparator zero coverage is inherited from matching the gate calibration coverage of zero.',
        secondary='Limited opportunities and harmful positive predictions reduce headroom. Only 20 calibration units; rank 19 selects the second-largest episode score.',
        components='No additive temporal margin exists in this source. Distance and mirror enter training-neighbor scales, not separate additive bounds. Their effects are not additively identifiable.',
        bugs='No quantile arithmetic or gate decision defect found by these checks. This is not an exhaustive code-correctness proof.',
        limits='Post hoc, fixed H40 only, no scenario/severity labels online. Beneficial opportunity below 50% does not prevent 50% total advice, which could include harm. No new observations or changes to certificates.')
    write(output/'diagnosis.json',report)
    lines=['# Frozen zero-coverage diagnosis','', 'Status: EXPLORATORY; immutable archive analysis, no new outcomes or tuned gates.','',
           'Primary explanation: conservative simultaneous episode-max bounds; selectors inherit zero target coverage.','',
           '| Condition | Positive learned top alternative /72 | Harmful positive /72 | Positive candidates blocked | Median positive advantage | Median bound | Calibration q (rank19/20) |',
           '|---|---:|---:|---:|---:|---:|---:|']
    for name,c in report['conditions'].items():
        t=c['test'];g=t['gate'];lines.append(f"| {name} | {t['learned']['positive_top_alternative']} | {t['learned']['harmful_positive_top_alternative']} | {g['positive_blocked']}/{g['positive_candidates']} | {g['positive_advantage']['median']:.3f} | {g['bound']['median']:.3f} | {c['calibration']['gate_quantiles']['full']['bound']:.3f} |")
    lines+=['', 'Reference opportunities: '+', '.join(f"{s}: {x['overall']['beneficial']}/{x['overall']['windows']}" for s,x in report['opportunity'].items())+'.',
            '', 'These counts limit strictly beneficial advice, not ordinary coverage. The full report contains action/epoch strata, both predictors, differential errors and calibration influence diagnostics.',
            '', *[f'{k}: {v}' for k,v in report['interpretation'].items()], '',
            'Next: freeze one temporal-transfer hypothesis and assess error factors on development data only. No positive method contribution follows from this diagnosis.']
    (output/'diagnosis.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    seal(output,'passed',None)
    print(json.dumps(dict(status='EXPLORATORY',output=str(output))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True);p.add_argument('--analysis',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();diagnose(a.raw,a.analysis,a.output)
