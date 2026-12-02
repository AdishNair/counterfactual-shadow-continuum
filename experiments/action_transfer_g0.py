"""Bounded snapshot/fork/replay validity gate, before any advisory dataset."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import itertools
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback
import xml.etree.ElementTree as ET

from csc.contracts import Branch, canonical, digest
from csc.safety import ActuatorGateway, TokenIssuer
from csc.sumo_adapter import build_network, demand_file
from csc.sumo_interventions import (DOMAIN, ACTION_CHOICES, ProductionWorld, Recorder, capture, metrics,
                                    plan, restore, rollout, start, warmup, snapshot_pending)
from experiments.sumo_o5 import environment, sha, write, seal
from experiments.cycle6_campaign import available_memory, terminate_tree

ROOT = Path(__file__).resolve().parents[1]
CASES = [dict(seed=s,scenario=scenario,sigma=0.) for s in (702001,702007) for scenario in ('moderate','saturated')]
CASES += [dict(seed=702007,scenario='moderate',sigma=.2)]


def different(left,right,path=''):
    if type(left)!=type(right): return [path]
    if isinstance(left,dict):
        if set(left)!=set(right):return [path+':keys']
        return [v for k in left for v in different(left[k],right[k],path+'/'+str(k))][:20]
    if isinstance(left,list):
        if len(left)!=len(right):return [path+':length']
        return [v for i,(a,b) in enumerate(zip(left,right)) for v in different(a,b,path+'/'+str(i))][:20]
    return [] if left==right else [path]


def prepare_demand(path,case):
    demand_file(path,case['seed'],'high' if case['scenario']=='saturated' else 'moderate',end=160)
    tree=ET.parse(path);root=tree.getroot();root.find('vType').set('sigma',str(case['sigma']))
    if case['scenario']=='saturated':
        for node in list(root.findall('vehicle')):root.remove(node)
        for t in range(160):
            for side in ('N','S','E','W'):
                ET.SubElement(root,'vehicle',id=f'{side}-{t}',type='car',route=side,depart=str(t),departSpeed='max')
    tree.write(path,encoding='utf-8',xml_declaration=True)
    due={}
    for v in root.findall('vehicle'):due.setdefault(int(v.attrib['depart']),[]).append(v.attrib['id'])
    return due


def check_backlog(trace,initial,due):
    previous=set(initial)
    for row in trace:
        expected=(previous|set(due.get(int(row['time'])-1,[])))-set(row['inserted'])
        if expected!=set(row['pending_ids']):raise RuntimeError('intended/inserted/backlog accounting mismatch')
        previous=set(row['pending_ids'])


def run_case(output,binary,network,case,index):
    directory=output/f'case-{index:02d}';directory.mkdir()
    routes=directory/'demand.rou.xml';due=prepare_demand(routes,case)
    production=reference=fresh=None
    try:
        production,command=start(binary,network,routes,case['seed'],directory/'production.log')
        history=warmup(production)
        anchor=capture(production,history,case['seed'],f'g0-{index}')
        state=anchor.hydrate()
        snapshot=directory/'decision-state.xml';production.simulation.saveState(str(snapshot))
        physical=Recorder(production).state()
        if snapshot_pending(snapshot)!=physical['pending_ids']:raise RuntimeError('snapshot pending inventory mismatch')
        write(directory/'native-clock.json',dict(original_spent_s=production.trafficlight.getSpentDuration('J1'),
            controller_elapsed_s=physical['controller_elapsed_s'],
            semantics='native spent counter is not restored by SUMO 1.28; deadline-derived static clock is compared exactly'))
        bundle=dict(contract=DOMAIN,case=case,anchor=anchor.envelope(),snapshot_sha256=sha(snapshot),
                    network_sha256=sha(network),demand_sha256=sha(routes),horizon=40,
                    actions=list(ACTION_CHOICES),initial_physical_state=physical,
                    continuation='single switch at declared offset, then hold target phase',
                    exogenous='intended departures/routes fixed; actual insertion/backlog endogenous',
                    randomness='saved SUMO RNG; action-dependent RNG consumption permitted; same-action exact replay required')
        bundle['reference_anchor_id']=digest(bundle);write(directory/'reference-anchor.json',bundle)
        capability=object();world=ProductionWorld(production,state,40,capability)
        issuer=TokenIssuer(domain_id=DOMAIN);gateway=ActuatorGateway(issuer,world,capability,f'g0-{index}')
        branch=Branch('production',f'g0-{index}',0,'PRODUCTION','KEEP',anchor.snapshot_id,100,139,DOMAIN)
        gateway.open_epoch(0,branch.branch_id);gateway.actuate(issuer.issue(branch,time.time()+60),'KEEP')
        factual=world.execute(capability);check_backlog(factual,physical['pending_ids'],due)
        after_factual=Recorder(production).state()
        write(directory/'factual.json',dict(trace=factual,metrics=metrics(factual),gateway_audit=gateway.audit,
                                          provenance='authoritative only within this declared SUMO test world'))
        reference,ref_command=start(binary,network,routes,case['seed'],directory/'reference.log')
        outcomes={}
        for repeat in range(2):
            order=list(ACTION_CHOICES) if repeat==0 else list(reversed(ACTION_CHOICES))
            for action in order:
                if sha(network)!=bundle['network_sha256'] or sha(routes)!=bundle['demand_sha256']:
                    raise ValueError('exogenous input identity changed')
                restored=restore(reference,ref_command,snapshot,bundle['snapshot_sha256'],directory/f'{repeat}-{action}.log')
                write(directory/f'{repeat}-{action}-native-clock.json',dict(native_spent_s=reference.trafficlight.getSpentDuration('J1'),
                    controller_elapsed_s=restored['controller_elapsed_s'],native_pending_ids=list(reference.simulation.getPendingVehicles()),
                    snapshot_pending_ids=restored['pending_ids']))
                if restored!=physical:
                    write(directory/f'{repeat}-{action}-restore-diff.json',dict(before=physical,restored=restored,differences=different(physical,restored)))
                    raise RuntimeError('exact restored physical-state mismatch')
                trace=rollout(reference,action,state,40);check_backlog(trace,physical['pending_ids'],due)
                result=dict(reference_anchor_id=bundle['reference_anchor_id'],action=action,repeat=repeat,
                            plan=plan(action,state.signal_phase,state.phase_elapsed,40),trace=trace,metrics=metrics(trace),
                            trace_sha256=digest(trace),provenance='offline simulator intervention reference; unavailable to online advice')
                write(directory/f'{repeat}-{action}.json',result)
                if action=='KEEP' and trace!=factual:raise RuntimeError('same-action trajectory mismatch')
                if action in outcomes and outcomes[action]['trace']!=trace:raise RuntimeError('repeated restore trajectory mismatch')
                outcomes[action]=result
        fresh,fresh_command=start(binary,network,routes,case['seed'],directory/'fresh.log')
        restored=restore(fresh,fresh_command,snapshot,bundle['snapshot_sha256'],directory/'fresh-KEEP.log')
        if restored!=physical or rollout(fresh,'KEEP',state,40)!=factual:raise RuntimeError('fresh process replay mismatch')
        if Recorder(production).state()!=after_factual:raise RuntimeError('reference mutated authoritative simulator')
        row=dict(case=case,reference_anchor_id=bundle['reference_anchor_id'],actions={a:r['metrics'] for a,r in outcomes.items()},
                 plan_count=len({digest(r['plan']) for r in outcomes.values()}),same_action_replays=3,
                 authoritative_state_preserved=True)
        write(directory/'checks.json',row)
        return row
    finally:
        for connection in (production,reference,fresh):
            if connection is not None:connection.close()


def run(output):
    config=json.loads((output/'configuration.json').read_text(encoding='utf-8'))
    binary,netconvert,_=environment()
    build_network(output,netconvert);network=output/'network.net.xml'
    rows=[]
    for index,case in enumerate(config['cases']):
        rows.append(run_case(output,binary,network,case,index))
    effects={a+'|'+b:any(any(r['actions'][a][k]!=r['actions'][b][k] for k in
             ('mean_queue','actual_insertions','throughput','delay_vehicle_seconds')) for r in rows)
             for a,b in itertools.combinations(ACTION_CHOICES,2)}
    insertion_effect=any(len({r['actions'][a]['actual_insertions'] for a in ACTION_CHOICES})>1 for r in rows if r['case']['scenario']=='saturated')
    if not all(effects.values()) or not insertion_effect:raise RuntimeError('action effects/insertion stress gate not demonstrated')
    write(output/'summary.json',dict(gate='G0',status='PASS',cases=len(rows),rollouts=len(rows)*12,
        all_pairwise_action_effects=effects,action_dependent_insertions=insertion_effect,
        rows=rows,limitations=['Simulator-defined conditional interventions, not physical outcomes.','Engineering replay gate, not a calibrated advisory result.']))


def validate(output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    status='failed';failure=None;samples=[]
    try:
        mem=available_memory();disk=shutil.disk_usage(output).free
        write(output/'preflight.json',dict(available_memory_bytes=mem,free_disk_bytes=disk,minimum_bytes=2*1024**3))
        if min(mem,disk)<2*1024**3:raise RuntimeError('2 GiB safety preflight blocked')
        _,_,env=environment()
        sources=list((ROOT/'csc').glob('*.py'))+[ROOT/p for p in ('experiments/__init__.py','experiments/action_transfer_g0.py',
            'experiments/sumo_o5.py','experiments/cycle6_campaign.py','experiments/cycle6_faults.py',
            'research/operational/CSC_ACTION_TRANSFER.md','tests/test_sumo_interventions.py')]
        hashes={}
        for source in sources:
            name=source.relative_to(ROOT);target=output/'source'/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,target);hashes[name.as_posix()]=sha(target)
        write(output/'source.json',dict(sha256=hashes,environment=env,head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()))
        write(output/'configuration.json',dict(cases=CASES,horizon=40,actions=list(ACTION_CHOICES),contract=DOMAIN,
                                              frozen_at=datetime.now(timezone.utc).isoformat()))
        command=[sys.executable,'-m','experiments.action_transfer_g0','run','--output',str(output)]
        write(output/'command.json',dict(argv=command,cwd=str(output/'source'),timeout_s=600))
        with (output/'stdout.txt').open('x',encoding='utf-8') as out,(output/'stderr.txt').open('x',encoding='utf-8') as err:
            child=subprocess.Popen(command,cwd=output/'source',stdout=out,stderr=err,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            began=time.monotonic()
            try:
                while child.poll() is None:
                    mem,disk=available_memory(),shutil.disk_usage(output).free
                    samples.append(dict(elapsed_s=time.monotonic()-began,available_memory_bytes=mem,free_disk_bytes=disk))
                    if min(mem,disk)<2*1024**3 or time.monotonic()-began>600:
                        raise RuntimeError('independent G0 resource/timeout stop')
                    time.sleep(.25)
                if child.returncode:raise RuntimeError(f'G0 child failed ({child.returncode}); see stderr.txt and case diagnostics')
            finally:
                if child.poll() is None:write(output/'owned-cleanup.json',dict(errors=terminate_tree(child)))
        if any(sha(ROOT/n)!=h for n,h in hashes.items()):raise RuntimeError('source changed during G0 gate')
        status='passed'
    except Exception as exc:
        failure=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
    finally:
        write(output/'monitor.json',samples);seal(output,status,failure)
    print(json.dumps(dict(output=str(output),status=status,failure=failure)),flush=True)
    return status


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('validate','run'));parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.command=='validate':
        if validate(args.output)!='passed':raise SystemExit(1)
    else:run(args.output)
