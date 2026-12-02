"""Final finite temporal-transfer study; reuses validated SUMO reference and workers."""
import argparse
from dataclasses import asdict,replace
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
import subprocess

from experiments.action_transfer_study import configuration,collect,run,episode,ROOT,SAFETY_BYTES
from experiments.sumo_o5 import environment,sha,write

# Magnitudes are departures from the declared rate=1, transition-credit=1 baseline.
FACTORS={'common_low':(.75,1.),'common_high':(.5,1.),'action_low':(1.,.5),'action_high':(1.,0.)}


def freeze(output,development=None):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    pilot=development is None
    if not pilot:
        d=json.loads((development/'development.json').read_text())
        if not d['factor_gate_passed']:raise ValueError('development error factors failed; no confirmation authorized')
    groups=[('development',8,812000)] if pilot else [('train',16,813000),('calibration',20,814000),('test',32,815000),('shift',32,816000)]
    episodes=[dict(episode_id=f'{split}-{i:02d}',split=split,seed=base+i,
                   production_policy='keep' if i%2==0 else 'queue') for split,count,base in groups for i in range(count)]
    sources=list((ROOT/'csc').glob('*.py'))+[ROOT/p for p in (
        'experiments/__init__.py','experiments/action_transfer_study.py','experiments/action_transfer_models.py',
        'experiments/action_transfer_analyze.py','experiments/action_transfer_verify.py','experiments/action_transfer_g0.py',
        'experiments/factual_transfer_study.py','experiments/factual_transfer_analyze.py','experiments/sumo_o5.py',
        'experiments/cycle6_campaign.py','experiments/cycle6_faults.py','research/operational/CSC_ACTION_TRANSFER.md',
        'tests/__init__.py','tests/test_factual_transfer.py')]
    hashes={}
    for p in sources:
        rel=p.relative_to(ROOT);target=output/'source'/rel;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,target);hashes[rel.as_posix()]=sha(target)
    _,_,env=environment()
    f=dict(version='factual-transfer-final-v1',status='development-only' if pilot else 'preregistered-confirmatory',
        collector_module='experiments.factual_transfer_study',source_sha256=hashes,environment=env,
        frozen_at=datetime.now(timezone.utc).isoformat(),git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        episodes=episodes,conditions=FACTORS,configuration={k:asdict(replace(configuration('action_strong'),
            shadow_service_rate=rate,intervention_transition_credit=credit).validate()) for k,(rate,credit) in FACTORS.items()},
        horizon_s=40,windows_per_episode=3,timeout_s=240 if pilot else 2400,
        minimum_memory_bytes=SAFETY_BYTES,startup_reserve_bytes=384*1024**2,
        actions=['KEEP','SWITCH_NOW','SWITCH_AFTER_5','SWITCH_AFTER_10','SWITCH_AFTER_15'],
        protocol=dict(category='empirical characterization; no new method or unconditional guarantee',
            hypothesis='Past factual residual has more incremental MAE value for absolute differential error under common than action-specific misspecification.',
            primary='Per episode: mean over windows 1/2 and four alternatives of |scale_no_mirror-|e_Delta|| minus |scale_full-|e_Delta||; contrast mean common low/high minus mean action low/high. Corrected utility predictor shared by every estimator; signed residual convention predicted minus reference.',
            primary_cohort='32 independent held-out test episodes, paired model conditions, chronological windows; epoch0 excluded from lagged primary only',
            practical_effect_vehicles=.25,primary_success='Factor checks pass; primary contrast >=.25 vehicle and paired episode-bootstrap 95% interval lower>0. Mirror-vs-placebo effects and shift are secondary; no universal transfer claim.',
            factors='Reference unchanged. Rate multipliers .75/.5 affect all actions; transition credits .5/0 differ from declared credit1 baseline and change only switch plans. These are model perturbations, not altered physical signal laws.',
            factor_gate='One development batch of 8 fresh seeds. Common high-minus-low factual MAE >.05 vehicle; action high-minus-low differential MAE >.05 vehicle; KEEP predictions identical between action settings and at least one alternative differs. Otherwise block confirmation, no search for replacement factors.',
            sampling='Independent Bernoulli demand plans, direction rates uniform .12-.28. All three H40 windows; no outcome filtering. Half episodes preassigned keep, half queue-responsive production. Equal-weight mixture is the target population; report strata and 50/50 weighted population estimates. Shift doubles intended departure rates after t100, as in reference harness.',
            information='Only anchored context/model estimates and previous completed production utility. No current reference, episode seed/ID, policy labels, error-family/severity labels or future demand as model features. Model identity/configuration known; fit separate estimators per model setting.',
            estimator='Existing training-only k5 per-action residual outcome predictor; reliability scales trained on leave-one-episode-out differential residuals, floor .25. Full uses context/action distance/absolute lagged mirror. no_mirror is strong action-aware comparator; no_distance and placebo ablations; context-only removes both.',
            placebo='Fixed seed9841 permutation of completed training residuals within production-action/current-phase/total-queue30 bins; fit placebo scale on permuted residuals. Query samples this pre-existing pool within the same bin using a fixed row hash; empty bins and first windows use zero. No evaluation outcome enters the pool. This preserves coarse context only, not the full joint context distribution.',
            comparators=['mirror_gate','context_selector','margin_selector','no_mirror','full','placebo_mirror','no_distance','production_only','oracle','always_advise'],
            certificate='Unmodified episode-max normalized optimism quantile alpha .1, calibration20 episodes; fixed gate never forced to advise. No autonomous actuation.',
            coverage='Separate actual alpha.1 certificate advice; fixed calibration-only score thresholds targeting .5/.8 for selectors. Exact retrospective rankings .5/.8/1 are explicitly diagnostic. Same predictions/actions; report coverage mismatch rather than assert matched online coverage.',
            secondary=['factual versus differential error association','mirror vs placebo incremental MAE','factor magnitude and structural checks','shift primary contrast','per-episode calibration violations','net utility','harm/all','harm/advised undefined when no advice','coverage','strict beneficial rate','oracle regret','risk-coverage diagnostic','branch/authority/replay completeness','resources'],
            uncertainty='5000 paired whole-episode percentile bootstrap resamples seed1981. Pair all conditions/windows within episode. One primary contrast, all subgroup/selector comparisons descriptive. Do not claim equivalence from null intervals.',
            precision='n32 permits approximate paired-normal 80% detection of standardized effect .495 (2.8/sqrt32); report development episode SD and implied detectable vehicle effect before confirmation. Feasibility-limited, not a guarantee of power at .25.',
            failures='No outcome exclusions. Preserve all files and requested denominators; stop on required-branch/reference failure, memory/disk below2GiB or deadline; incomplete collection cannot confirm. One confirmation, no same-identity reruns.',
            budget='2 workers, serial model pools and independent episode processes, 2 SUMO processes. No brokers/containers. Parent samples host RAM/disk every250ms; 2GiB floor plus384MiB startup reserve.',
            g0='Unchanged intervention/reference implementation and signal rules. Existing exact replay gate reused; exact factual replay required at every new window. Simulator-defined, no physical-world claim.'))
    if not pilot:
        f['development']=dict(path=str(development.resolve()),sha256=sha(development/'development.json'),
            episode_sd=d['primary_development_sd'],approximate_detectable_effect=d['approximate_detectable_at_n32'])
        f['precollection_source_completion']='Uncollected final freeze v1 superseded before any confirmation: complete the prespecified context-stratified development-residual permutation control and reporting checks. Primary hypothesis, factors, seeds, sample sizes and success criterion unchanged.'
    write(output/'frozen.json',f)
    print(json.dumps(dict(frozen=str(output),sha256=sha(output/'frozen.json'),episodes=len(episodes),status=f['status'])))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['freeze','collect','run','episode'])
    p.add_argument('--output',type=Path,required=True);p.add_argument('--frozen',type=Path);p.add_argument('--episode-id');p.add_argument('--development',type=Path)
    a=p.parse_args()
    if a.command=='freeze':freeze(a.output,a.development)
    elif a.command=='collect':collect(a.frozen,a.output)
    elif a.command=='run':run(a.output)
    else:episode(a.output,a.episode_id)
