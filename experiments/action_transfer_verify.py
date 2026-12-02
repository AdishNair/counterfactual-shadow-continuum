"""Verify immutable intervention archives, source closure and requested denominators."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from types import SimpleNamespace

from csc.advice import worker_contract
from csc.branches import BranchManager,MultiBranchScheduler
from csc.compare import utility
from csc.contracts import Anchor,Config,digest
from csc.sumo_interventions import ACTION_CHOICES,forecast_events,metrics
from experiments.sumo_o5 import sha,write,seal


def verify(raw,output):
    raw=raw.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    manifest=json.loads((raw/'manifest.json').read_text(encoding='utf-8'))
    frozen=json.loads((raw/'frozen.json').read_text(encoding='utf-8'))
    if any(sha(raw/n)!=h for n,h in manifest['sha256'].items()):raise ValueError('archive artifact hash mismatch')
    if any(sha(raw/'source'/n)!=h for n,h in frozen['source_sha256'].items()):raise ValueError('source closure hash mismatch')
    root=Path(__file__).resolve().parents[1]
    for p in (root/'csc').glob('*.py'):
        if frozen['source_sha256'].get('csc/'+p.name)!=sha(p):raise ValueError('verification needs collection-identical CSC source')
    rows=[json.loads(p.read_text(encoding='utf-8')) for p in sorted(raw.glob('*/window-*/observation.json'))]
    branches=references=0;states=[]
    for row in rows:
        path=raw/row['episode_id']/f"window-{row['epoch']}";anchor=Anchor.from_envelope(row['anchor'])
        if asdict(anchor.hydrate())!=row['state']:raise ValueError('anchor/state mismatch')
        if sha(path/'state.xml')!=row['snapshot_sha256']:raise ValueError('snapshot identity mismatch')
        factual=json.loads((path/'factual.json').read_text(encoding='utf-8'))
        demand=raw/row['episode_id']/'demand.rou.xml';dh=sha(demand);nh=sha(raw/'network.net.xml')
        contract=json.loads((demand.parent/'demand-contract.json').read_text(encoding='utf-8'))
        if contract['sha256']!=dh:raise ValueError('intended departure plan changed')
        for action in ACTION_CHOICES:
            ref=json.loads((path/(action+'-reference.json')).read_text(encoding='utf-8'))
            if (ref['anchor_hash']!=anchor.snapshot_id or ref['snapshot_sha256']!=row['snapshot_sha256'] or
                    ref['demand_sha256']!=dh or ref['network_sha256']!=nh or
                    metrics(ref['trace'])!=ref['metrics'] or digest(ref['trace'])!=row['reference_trace_hashes'][action] or
                    ref['metrics']['utility']!=row['reference'][action]):
                raise ValueError('reference input/trajectory/utility mismatch')
            if action==row['production_action'] and ref['trace']!=factual['trace']:raise ValueError('same-action replay mismatch')
            references+=1
        events=forecast_events(anchor,frozen['horizon_s'])
        for condition,config in frozen['configuration'].items():
            cfg=Config(**config).validate();planned=MultiBranchScheduler().plan(anchor,cfg,row['episode_id'],row['epoch'],row['production_action'])
            archive=json.loads((path/(condition+'-workers.json')).read_text(encoding='utf-8'))
            if archive['model_contract']!=worker_contract(cfg):raise ValueError('worker model/utility source identity mismatch')
            outcomes={r['branch_id']:r for r in archive['results']}
            if set(outcomes)!={b.branch_id for b in planned[1:]}:raise ValueError('requested branch set mismatch')
            for branch in planned[1:]:
                result=outcomes[branch.branch_id]
                request=dict(branch=asdict(branch),anchor=anchor.envelope(),events=[asdict(e) for e in events])
                BranchManager.validate_worker_result(SimpleNamespace(config=cfg),request,result)
                if metrics(result['trace'])!=result['metrics'] or utility(result['metrics'],cfg)!=row['predictions'][condition][branch.action]:
                    raise ValueError('model metric/prediction mismatch')
                branches+=1
        states.append(row['row_id'])
    expected=len(frozen['episodes'])*frozen['windows_per_episode']
    if len(set(states))!=len(states) or len(rows)>expected:raise ValueError('duplicate/unplanned epoch denominator')
    complete=manifest['status']=='passed' and len(rows)==expected
    if manifest['status']=='passed' and not complete:raise ValueError('successful archive lacks planned epochs')
    report=dict(archive_status=manifest['status'],verification='COMPLETE' if complete else 'PARTIAL_NOT_CONFIRMATORY',
        planned_episodes=len(frozen['episodes']),planned_windows=expected,verified_windows=len(rows),
        uncollected_planned_windows=expected-len(rows),verified_model_branches=branches,verified_reference_rollouts=references,
        verified_same_action_replays=len(rows),artifact_hashes=len(manifest['sha256']),
        raw_manifest_sha256=sha(raw/'manifest.json'),verifier_sha256=sha(Path(__file__)),
        scope='Archive/source/feature/metric consistency; this does not re-execute SUMO or establish statistical reliability.')
    write(output/'verification.json',report);seal(output,'passed');print(json.dumps(report))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();verify(a.raw,a.output)
