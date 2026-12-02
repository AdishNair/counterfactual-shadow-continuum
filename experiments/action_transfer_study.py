"""Frozen, bounded SUMO collection for action-transfer advice; no policy promotion."""
import argparse
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time
import traceback
import xml.etree.ElementTree as ET

from csc.advice import worker_contract
from csc.branches import BranchManager,MultiBranchScheduler
from csc.contracts import canonical,digest
from csc.compare import utility
from csc.os_metrics import process_metrics
from csc.safety import ActuatorGateway,TokenIssuer
from csc.sumo_interventions import (DOMAIN,ACTION_CHOICES,ProductionWorld,Recorder,capture,forecast_events,
                                    metrics,restore,rollout,snapshot_pending,start,warmup)
from experiments.action_transfer_g0 import check_backlog,different
from experiments.cycle6_campaign import available_memory,terminate_tree
from experiments.sumo_o5 import environment,sha,write,seal

ROOT=Path(__file__).resolve().parents[1]
CONDITIONS={'common_mild':(1.15,0.),'common_strong':(1.5,0.),
            'action_mild':(1.,.5),'action_strong':(1.,1.)}
SAFETY_BYTES=2*1024**3


def configuration(condition):
    from csc.contracts import Config
    rate,credit=CONDITIONS[condition]
    return Config(domain_id=DOMAIN,duration_epochs=3,warmup_epochs=0,horizon_ticks=40,shadow_count=4,
        execution_mode='asynchronous',worker_mode='warm',max_shadow_slots=2,max_pending_shadow_tasks=8,
        shadow_service_rate=rate,intervention_transition_credit=credit,shadow_timeout_s=8,
        worker_max_tasks=1000,worker_max_lifetime_s=1800).validate()


def verify(directory):
    f=json.loads((directory/'frozen.json').read_text(encoding='utf-8'))
    for name,h in f['source_sha256'].items():
        if sha(directory/'source'/name)!=h:raise ValueError('frozen source closure mismatch: '+name)
    return f


def freeze(output,pilot):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    g0=ROOT/'results/action-transfer-g0-20261112-v5'
    manifest=json.loads((g0/'manifest.json').read_text(encoding='utf-8'))
    if manifest['status']!='passed':raise ValueError('G0 has not passed')
    if any(sha(g0/name)!=h for name,h in manifest['sha256'].items()):raise ValueError('G0 artifact corruption')
    sources=list((ROOT/'csc').glob('*.py'))+[ROOT/p for p in (
        'experiments/__init__.py','experiments/action_transfer_study.py','experiments/action_transfer_models.py',
        'experiments/action_transfer_verify.py',
        'experiments/action_transfer_g0.py','experiments/sumo_o5.py','experiments/cycle6_campaign.py',
        'experiments/cycle6_faults.py','research/operational/CSC_ACTION_TRANSFER.md','tests/__init__.py')]
    optional=ROOT/'experiments/action_transfer_analyze.py'
    if optional.exists():sources.append(optional)
    sources+=list((ROOT/'tests').glob('test_*advice*.py'))+[ROOT/'tests/test_sumo_interventions.py',ROOT/'tests/test_action_transfer_models.py',ROOT/'tests/test_action_transfer_analysis.py']
    hashes={}
    for p in sources:
        rel=p.relative_to(ROOT);target=output/'source'/rel;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,target);hashes[rel.as_posix()]=sha(target)
    groups=[('pilot',6,703000)] if pilot else [('train',12,704000),('calibration',20,705000),('test',24,706000),('shift',24,707000)]
    episodes=[dict(episode_id=f'{split}-{i:02d}',seed=base+i,split=split) for split,count,base in groups for i in range(count)]
    _,_,env=environment()
    spec=dict(version='action-transfer-study-v2',status='development-pilot' if pilot else 'preregistered-confirmatory',
        frozen_at=datetime.now(timezone.utc).isoformat(),source_sha256=hashes,environment=env,
        git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        g0_manifest_sha256=sha(g0/'manifest.json'),episodes=episodes,conditions=CONDITIONS,
        configuration={name:asdict(configuration(name)) for name in CONDITIONS},
        actions=ACTION_CHOICES,horizon_s=40,windows_per_episode=3,
        protocol=dict(question='Can trained action-sensitive scales improve calibrated selective advice; when does historical mirror information transfer?',
            independent_unit='seed/demand-plan episode; paired across windows, actions and model conditions',
            split='disjoint episode seeds, train then calibration then test then shifted episodes; no shared scenario realization',
            demand='per-episode independent uniform direction rates .12-.28; Bernoulli intended departures each second; shift doubles rates after t=100',
            reference='G0 contract, sigma=.2, saved RNG, single-window intervention then hold, exact production-action replay at every window',
            production='KEEP if anchored queue in current green direction >= other direction, otherwise SWITCH_NOW; no advisory actuation',
            utility='negative mean halted incoming vehicles plus pending intended insertions, vehicle units',
            primary='paired test-episode mean net utility versus keeping production; full gate versus strongest calibration-selected baseline; fixed alpha=.1',
            practical_improvement=1.,coverage_requirement=.5,
            secondary=['harm/advised','harm/all requested epochs','coverage','selective regret','risk-coverage AURC',
                'bound violations','prediction MAE','shift degradation','branch failures','worker CPU/RSS','advice latency'],
            uncertainty='5000 paired whole-episode bootstrap resamples, percentile 95%; descriptive with n=24; no epoch-iid intervals; primary contrast fixed before test',
            multiple_comparisons='one pooled primary contrast; four conditions and all ablations secondary, no unadjusted confirmatory subgroup claims',
            sample_rationale='finite feasibility design: 24 independent test seeds; approximate paired-normal 80% detectable standardized effect .6 at two-sided .05; no equivalence claim',
            baselines=['unit quantile','without distance','without mirror','mirror-only','context-only','top-two margin',
                       'ensemble disagreement','historical residual','placebo past mirror','random abstention','always advise','oracle'],
            matched_coverage='calibration-only online thresholds target .5/.8; actual coverages reported. Exact retrospective score-ranked curves at .5/.8/1 are diagnostic only, never online advice or forced negative-bound certificates',
            positive_gate='No superiority claim unless independent test contrast CI excludes zero, >=1 vehicle relevance, full certificate reaches >=50% coverage, and matched-coverage comparisons support it. If coverage or fairness insufficient, retain negative/inconclusive result.',
            missing='preserve partial files and all requested denominators; stop on invalid reference or failed required workers, no confirmatory result from partial collection',
            exclusions='none based on outcomes; invalid references are engineering gate failures, not removable unfavorable samples',
            stopping='one finite collection; 1800s timeout, available host memory/disk >=2GiB throughout; preserve every failure; no same-identity reruns',
            resource_budget='2 concurrent reusable Python workers; model conditions serial with a separate pool per condition/window; independent episode process; 2 SUMO processes; max five queued estimates per condition; no Docker/brokers',
            information='online aggregate anchors, legal plans, predictions and previous completed production windows only; no route files/current realized outcomes/unexecuted references/scenario labels in predictor/gate'),
        timeout_s=1800,minimum_memory_bytes=SAFETY_BYTES,startup_reserve_bytes=384*1024**2)
    spec['protocol']['models']='Analytical aggregate green service 1 vehicle/s; common-mode rate x1.15/x1.5, action-specific transition service credit .5/1.0 of target-green service during yellow/all-red. No authoritative signal semantics change. All selectors share a k=5 per-action residual-corrected predictor trained only on development episodes. Error scale k=5 LOO absolute differential residual, floor .25; episode-max normalized calibration alpha=.1.'
    spec['protocol']['baseline_selection']='Choose strongest noncertificate selector by calibration net utility with calibration-only threshold targeting the full gate calibration coverage. Report actual test coverage mismatch; pooled contrast alone cannot establish matched-coverage superiority.'
    spec['protocol']['matched_diagnostics']='Exact retrospective 50% action-score comparison uses whole-episode paired bootstrap, re-ranking each resample. It cannot establish online threshold availability. A positive result additionally requires all selected full certificates positive in every error condition at 50%; no forcing negative-bound advice.'
    if not pilot:
        pilot_analysis=ROOT/'results/action-transfer-pilot-analysis-20261112-v1'
        pm=json.loads((pilot_analysis/'manifest.json').read_text(encoding='utf-8'))
        if pm['status']!='passed' or any(sha(pilot_analysis/n)!=h for n,h in pm['sha256'].items()):raise ValueError('pilot analysis not verified')
        spec['development_pilot']=dict(analysis_manifest_sha256=sha(pilot_analysis/'manifest.json'),
            variance=json.loads((pilot_analysis/'summary.json').read_text(encoding='utf-8')),
            interpretation='6 independent pilot episodes; error-proxy SD 1.36-1.57, approximate proxy detectable .78-.90 at n24. Not a paired-method power estimate; sample size is feasibility-limited and practical target remains 1 vehicle.')
        resource_pilot=ROOT/'results/action-transfer-pilot-20261112-v3'
        rm=json.loads((resource_pilot/'manifest.json').read_text(encoding='utf-8'))
        if rm['status']!='passed' or any(sha(resource_pilot/n)!=h for n,h in rm['sha256'].items()):raise ValueError('resource pilot not verified')
        spec['resource_pilot']=dict(manifest_sha256=sha(resource_pilot/'manifest.json'),
            reason='v1 main collection safety-stopped before calibration/test; successor reduces idle workers and isolates episode heaps, without changing model/statistical settings')
    write(output/'frozen.json',spec)
    print(json.dumps(dict(frozen=str(output),sha256=sha(output/'frozen.json'),episodes=len(episodes))))


def demand(path,seed,shift):
    rng=random.Random(seed);root=ET.Element('routes')
    ET.SubElement(root,'vType',id='car',accel='2.6',decel='4.5',sigma='.2',length='5',minGap='2.5',maxSpeed='13.89')
    for side,other in [('N','S'),('S','N'),('E','W'),('W','E')]:
        ET.SubElement(root,'route',id=side,edges=f'{side}_in {other}_out')
    rates={s:rng.uniform(.12,.28) for s in ('N','S','E','W')};due={}
    for tick in range(240):
        for side,rate in rates.items():
            if rng.random()<rate*(2 if shift and tick>=100 else 1):
                vid=f'{side}-{tick}';due.setdefault(tick,[]).append(vid)
                ET.SubElement(root,'vehicle',id=vid,type='car',route=side,depart=str(tick),departSpeed='max')
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
    return due,rates


def collect_episode(output,episode,binary,network,configurations=None,decision_probe=None):
    configurations=configurations or {name:configuration(name) for name in CONDITIONS}
    policy=episode.get('production_policy','queue')
    if policy not in ('keep','queue'):raise ValueError('unknown declared production policy')
    path=output/episode['episode_id'];path.mkdir();routes=path/'demand.rou.xml'
    due,rates=demand(routes,episode['seed'],episode['split']=='shift')
    write(path/'demand-contract.json',dict(episode=episode,intended_rates=rates,sha256=sha(routes),offline_only=True))
    prod=ref=None;rows=[]
    try:
        prod,command=start(binary,network,routes,episode['seed'],path/'production.log')
        ref,ref_command=start(binary,network,routes,episode['seed'],path/'reference.log')
        history=warmup(prod)
        for epoch in range(3):
            window=path/f'window-{epoch}';window.mkdir()
            wall=time.time();anchor=capture(prod,history,episode['seed'],episode['episode_id'],epoch);state=anchor.hydrate()
            current=state.queue_ns if state.signal_phase=='NS_GREEN' else state.queue_ew
            other=state.queue_ew if state.signal_phase=='NS_GREEN' else state.queue_ns
            p='KEEP' if policy=='keep' or current>=other else 'SWITCH_NOW'
            snapshot=window/'state.xml';prod.simulation.saveState(str(snapshot));snapshot_hash=sha(snapshot)
            physical=Recorder(prod).state()
            if snapshot_pending(snapshot)!=physical['pending_ids']:raise RuntimeError('snapshot pending inventory mismatch')
            if decision_probe is not None:
                decision_probe(window, anchor, state, physical, prod, ref)
            events=forecast_events(anchor,40);predictions={};worker_rows={};branches=None
            for condition,config in configurations.items():
                manager=BranchManager(config)
                try:
                    branches=MultiBranchScheduler().plan(anchor,manager.config,episode['episode_id'],epoch,p)
                    results=manager.collect(manager.launch(branches[1:],anchor,events))
                    worker_rows[condition]=results
                    write(window/f'{condition}-workers.json',dict(model_contract=worker_contract(manager.config),results=results,
                        resource_state=manager.resource_state(),available_at=time.time(),anchored_at=wall))
                    if any(r is None or r.get('status')!='REPORTED' for r in results):raise RuntimeError('required model branch failed; preserve requested denominator')
                    predictions[condition]={r['action']:utility(r['metrics'],manager.config) for r in results}
                    if set(predictions[condition])!=set(ACTION_CHOICES):raise RuntimeError('model requested action set incomplete')
                finally:
                    manager.close()
                    write(window/f'{condition}-cleanup.json',manager.resource_state())
            cap=object();world=ProductionWorld(prod,state,40,cap);issuer=TokenIssuer(domain_id=DOMAIN)
            gateway=ActuatorGateway(issuer,world,cap,episode['episode_id'])
            gateway.open_epoch(epoch,branches[0].branch_id);gateway.actuate(issuer.issue(branches[0],time.time()+60),p)
            factual=world.execute(cap);check_backlog(factual,physical['pending_ids'],due)
            after=Recorder(prod).state();reference={};refhashes={}
            write(window/'factual.json',dict(action=p,trace=factual,metrics=metrics(factual),gateway_audit=gateway.audit))
            for action in ACTION_CHOICES:
                loaded=restore(ref,ref_command,snapshot,snapshot_hash,window/(action+'.log'))
                if loaded!=physical:
                    write(window/(action+'-restore-diff.json'),dict(paths=different(physical,loaded),original=physical,loaded=loaded))
                    raise RuntimeError('exact reference state restoration failed')
                trace=rollout(ref,action,state,40);check_backlog(trace,physical['pending_ids'],due)
                write(window/(action+'-reference.json'),dict(action=action,trace=trace,metrics=metrics(trace),
                    anchor_hash=anchor.snapshot_id,snapshot_sha256=snapshot_hash,demand_sha256=sha(routes),network_sha256=sha(network),
                    provenance='offline simulator-defined intervention reference, forbidden as current online features'))
                if action==p and trace!=factual:raise RuntimeError('production-action reference replay mismatch')
                reference[action]=metrics(trace)['utility'];refhashes[action]=digest(trace)
            if Recorder(prod).state()!=after:raise RuntimeError('shadow reference changed production')
            row=dict(**episode,epoch=epoch,row_id=f"{episode['episode_id']}:{epoch}",state=asdict(state),anchor=anchor.envelope(),
                production_action=p,predictions=predictions,reference=reference,reference_trace_hashes=refhashes,
                snapshot_sha256=snapshot_hash,reference_completed_at=time.time(),predictions_completed_before_reference=True,
                authoritative_trajectory_preserved=True,controller_resource=process_metrics(),
                worker_cpu_ms={k:sum(r['runtime']['cpu_ms'] for r in v) for k,v in worker_rows.items()})
            write(window/'observation.json',row);rows.append(row);history.extend(factual)
        write(path/'complete.json',dict(episode=episode,windows=len(rows),same_action_replays=len(rows)))
        return rows
    finally:
        try:
            if ref is not None:ref.close()
        finally:
            if prod is not None:prod.close()


def run(output):
    f=json.loads((output/'frozen.json').read_text(encoding='utf-8'));binary,netconvert,_=environment()
    from csc.sumo_adapter import build_network
    build_network(output,netconvert);rows=[]
    for episode in f['episodes']:
        argv=[sys.executable,'-m',f.get('collector_module','experiments.action_transfer_study'),'episode','--output',str(output),'--episode-id',episode['episode_id']]
        child=subprocess.Popen(argv,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        write(output/(episode['episode_id']+'-process.json'),dict(pid=child.pid,argv=argv))
        try:
            code=child.wait(timeout=120)
            if code:raise RuntimeError('independent episode process failed: '+episode['episode_id'])
            rows.extend(json.loads((output/episode['episode_id']/f'window-{i}/observation.json').read_text(encoding='utf-8')) for i in range(3))
            print(json.dumps(dict(completed=episode['episode_id'],windows=len(rows))),flush=True)
        finally:
            if child.poll() is None:write(output/(episode['episode_id']+'-cleanup.json'),dict(errors=terminate_tree(child)))
    write(output/'dataset.json',rows)
    write(output/'summary.json',dict(status='collected',episodes=len(f['episodes']),windows=len(rows),
        requested_model_branches=len(rows)*len(f['conditions'])*5,reference_rollouts=len(rows)*5,
        same_action_replays=len(rows),authority_mismatches=0,conditions=list(f['conditions'])))


def episode(output,episode_id):
    f=json.loads((output/'frozen.json').read_text(encoding='utf-8'))
    case=next(e for e in f['episodes'] if e['episode_id']==episode_id)
    binary,_,_=environment()
    from csc.contracts import Config
    collect_episode(output,case,binary,output/'network.net.xml',
                    {k:Config(**v).validate() for k,v in f['configuration'].items()})


def collect(frozen,output):
    frozen=frozen.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    status='failed';failure=None;samples=[]
    try:
        f=verify(frozen);mem=available_memory();disk=shutil.disk_usage(output).free
        write(output/'preflight.json',dict(available_memory_bytes=mem,free_disk_bytes=disk,minimum_bytes=SAFETY_BYTES,
            startup_reserve_bytes=f['startup_reserve_bytes']))
        if mem<SAFETY_BYTES+f['startup_reserve_bytes'] or disk<SAFETY_BYTES:raise RuntimeError('2 GiB floor plus startup reserve preflight blocked')
        for n,h in f['source_sha256'].items():
            if sha(ROOT/n)!=h:raise RuntimeError('working source differs from frozen closure: '+n)
        _,_,env=environment()
        if env!=f['environment']:raise RuntimeError('SUMO/package identity differs from frozen environment')
        shutil.copyfile(frozen/'frozen.json',output/'frozen.json')
        shutil.copytree(frozen/'source',output/'source')
        argv=[sys.executable,'-m',f.get('collector_module','experiments.action_transfer_study'),'run','--output',str(output)]
        write(output/'command.json',dict(argv=argv,cwd=str(output/'source'),frozen_sha256=sha(frozen/'frozen.json')))
        with (output/'stdout.txt').open('x',encoding='utf-8') as out,(output/'stderr.txt').open('x',encoding='utf-8') as err:
            child=subprocess.Popen(argv,cwd=output/'source',stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            write(output/'owned-collector.json',dict(pid=child.pid,argv=argv))
            began=time.monotonic()
            try:
                while child.poll() is None:
                    mem,disk=available_memory(),shutil.disk_usage(output).free;elapsed=time.monotonic()-began
                    samples.append(dict(elapsed_s=elapsed,available_memory_bytes=mem,free_disk_bytes=disk,collector_resource=process_metrics(child.pid)))
                    if min(mem,disk)<SAFETY_BYTES or elapsed>f['timeout_s']:raise RuntimeError('independent resource/timeout stop')
                    time.sleep(.25)
                if child.returncode:raise RuntimeError(f'collection child failed ({child.returncode}); inspect stderr/partial episodes')
            finally:
                if child.poll() is None:write(output/'owned-cleanup.json',dict(errors=terminate_tree(child)))
        if any(sha(ROOT/n)!=h for n,h in f['source_sha256'].items()):raise RuntimeError('source changed during collection')
        status='passed'
    except Exception as exc:failure=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
    finally:write(output/'monitor.json',samples);seal(output,status,failure)
    print(json.dumps(dict(status=status,output=str(output),failure=failure)))
    if status!='passed':raise SystemExit(1)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=('freeze','collect','run','episode'))
    p.add_argument('--output',type=Path,required=True);p.add_argument('--frozen',type=Path);p.add_argument('--pilot',action='store_true')
    p.add_argument('--episode-id')
    a=p.parse_args()
    if a.command=='freeze':freeze(a.output,a.pilot)
    elif a.command=='collect':collect(a.frozen,a.output)
    elif a.command=='episode':episode(a.output,a.episode_id)
    else:run(a.output)
