"""Reduce verified comparative archives; seed units, original denominators, no tuning."""
from collections import defaultdict
import argparse
import json
from pathlib import Path
import shutil
import statistics

from experiments.architecture_study import sha, write, seal, interval
from csc.runner import distribution


def report(source, output):
    source,output=source.resolve(),output.resolve()
    archive=json.loads((source/'archive.json').read_text())
    for n,h in archive['sha256'].items():
        if sha(source/n)!=h: raise ValueError('archive hash mismatch: '+n)
    output.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(__file__,output/'method.py')
    rows=[json.loads(l) for l in (source/'index.jsonl').read_text().splitlines()] if (source/'index.jsonl').exists() else []
    planned=json.loads((source/'design.json').read_text())
    assert len({r['index'] for r in rows})==len(rows)
    for r in rows:
        assert all(r[k]==planned[r['index']][k] for k in ('domain','seed','cell','policy','mode','submission_order'))
    groups=defaultdict(list)
    trajectories=defaultdict(set)
    workload=defaultdict(set)
    failure_counts=defaultdict(int)
    for r in rows:
        path=source/r['run']
        native=json.loads((path/'manifest.json').read_text())
        for n,h in native['artifact_hashes'].items():
            if sha(path/n)!=h: raise ValueError('native hash mismatch')
        c=native['config']
        records=[json.loads(l) for l in (path/'resource_metrics.jsonl').read_text().splitlines()]
        records=[v for v in records if v['epoch']>=c['warmup_epochs']]
        def values(key): return [v[key] for v in records if v.get(key) is not None]
        for key in ('production_path_ms','production_interval_ms','coordinator_rss_bytes','coordinator_python_current_bytes'):
            r['metrics'][key]=distribution(values(key))
        r['metrics']['observed_offered_assignments_s']=(c['shadow_count']+c['mirror_count'])*r['metrics']['epochs']/r['metrics']['measured_production_s']
        r['metrics']['ideal_assignment_capacity_upper_s']=c['max_shadow_slots']/c['shadow_injected_delay_s'] if c['shadow_injected_delay_s'] else None
        r['metrics']['worker_failures_max']=max(values('worker_failures'))
        r['metrics']['production_epochs']=r['summary']['epochs_total']
        groups[(r['domain'],r['cell']['name'],r['policy'],r['mode'])].append(r)
        trajectories[(r['domain'],r['seed'])].add(r['summary']['production_semantic_sha256'])
        workload[(r['domain'],r['seed'])].add(r['summary']['workload_sha256'])
        for k,v in r['summary']['shadow_lifecycle_counts'].items():failure_counts[k]+=v
    cells=[]
    for key,runs in sorted(groups.items()):
        metrics={k:interval([r['metrics'][k] for r in runs]) for k in ('complete_fraction','complete_sets_per_provisioned_slot_second','completed_k','admitted_k','requested_k','observed_offered_assignments_s')}
        metrics.update({k:interval([r['metrics'][k]['p95'] for r in runs]) for k in ('production_path_ms','production_interval_ms')})
        cells.append(dict(domain=key[0],cell=key[1],policy=key[2],mode=key[3],n_seeds=len(runs),metrics=metrics))
    paired=[]
    for key,runs in sorted(groups.items()):
        if key[3]!='csc' or key[2]=='fifo':continue
        baseline={r['seed']:r for r in groups.get((key[0],key[1],'fifo','csc'),[])}
        common=[r for r in runs if r['seed'] in baseline]
        differences=[r['metrics']['complete_fraction']-baseline[r['seed']]['metrics']['complete_fraction'] for r in common]
        delta=interval(differences)
        paired.append(dict(domain=key[0],cell=key[1],policy=key[2],n_paired_seeds=len(common),
                           comparator_minus_fifo=delta,predeclared_local_criterion=(len(common)==6 and delta['mean']>=.05 and delta['lower95']>0) if delta else False))
    reuse={}
    frozen=Path(json.loads((source/'identity.json').read_text())['freeze'])/'source'
    categories={
      'common_lifecycle_authority':['worker','warm','executor','pending','sync','store','safety'],
      'mixed_coordination_registry_traffic_hooks':['contracts','branches','compare','async_runner','runner','domains'],
      'traffic_models_and_sumo':['world','sumo_adapter'], 'cloud_queueing':['cloud_domain']}
    for category,names in categories.items():
        reuse[category]={}
        for name in names:
            p=frozen/'csc'/(name+'.py')
            reuse[category][name]=dict(nonblank_lines=sum(bool(l.strip()) for l in p.read_text().splitlines()),sha256=sha(p))
    summary=dict(status=archive['status'],completed=len(rows),planned=len(planned),independent_seed_count=len({r['seed'] for r in rows}),
                 seed_unit='workload seed; correlated conditions remain paired',source_archive_sha256=sha(source/'archive.json'),
                 method_sha256=sha(__file__),cells=cells,paired=paired,code_reuse=reuse,
                 trajectory_mismatch_groups=sum(len(v)!=1 for v in trajectories.values()),
                 workload_mismatch_groups=sum(len(v)!=1 for v in workload.values()),
                 production_epochs=sum(r['summary']['epochs_total'] for r in rows),
                 unauthorized_mutations=sum(r['summary']['unauthorized_production_mutations_from_shadow'] for r in rows),
                 replayed_branches=sum(r['replay']['branches_replayed'] for r in rows),lifecycle_counts=dict(failure_counts),
                 limits=['No physical cloud scaling; local queueing world and authored J1.',
                         'Cellwise bootstrap intervals descriptive, n=6, no familywise discovery/equivalence claim.',
                         'Model CPU omits startup and unobserved work; slot-time denominator includes drain.',
                         'Code line counts do not measure development effort; mixed modules retain traffic hooks.',
                         'No prospective held-out mirror reliability experiment or policy promotion.'])
    write(output/'summary.json',summary)
    write(output/'run-metrics.json',rows)
    if archive['status']=='COMPLETE':
        assert len(rows)==len(planned)==324
        assert not summary['trajectory_mismatch_groups'] and not summary['workload_mismatch_groups']
        assert summary['unauthorized_mutations']==0
    with (output/'cross_domain_table.tex').open('x') as f:
        f.write('\\begin{table*}[t]\n\\caption{Timely complete requested-set evidence (percent), six seed units per cell. Values are seed means; all requested work stays in the denominator.}\\label{tab:cross-domain}\n\\centering\\begin{tabular}{llrrrr}\\toprule\nDomain & Condition & FIFO & Mirror-first & EDF & Whole-set \\\\\n\\midrule\n')
        for domain in sorted({r['domain'] for r in rows}):
            for cell in sorted({r['cell']['name'] for r in rows if r['mode']=='csc'}):
                vals=[]
                for policy in ('fifo','mirror_first','edf','complete_set'):
                    group=groups.get((domain,cell,policy,'csc'),[])
                    vals.append(f'{100*statistics.mean(r["metrics"]["complete_fraction"] for r in group):.1f}' if group else '--')
                label='Cloud queue' if domain.startswith('cloud') else 'J1 traffic'
                f.write(label+' & '+cell.replace('_',' ')+' & '+' & '.join(vals)+' \\\\\n')
        f.write('\\bottomrule\\end{tabular}\\end{table*}\n')
    if archive['status']!='COMPLETE':
        seal(output,'PARTIAL_ANALYSIS')
        print(json.dumps(dict(status=archive['status'],completed=len(rows),planned=len(planned))))
        return
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    domains=sorted({r['domain'] for r in rows})
    fig,axes=plt.subplots(1,len(domains),figsize=(10,3.5),layout='constrained',squeeze=False)
    policies=('fifo','mirror_first','edf','complete_set')
    labels=('FIFO','Mirror-first','EDF','Whole-set')
    for ax,domain in zip(axes[0],domains):
        conditions=sorted({r['cell']['name'] for r in rows if r['mode']=='csc'})
        for i,(policy,label) in enumerate(zip(policies,labels)):
            vals=[100*statistics.mean(r['metrics']['complete_fraction'] for r in groups[(domain,c,policy,'csc')]) for c in conditions]
            ax.bar([j+(i-1.5)*.2 for j in range(len(conditions))],vals,width=.19,label=label)
        ax.set(xticks=range(len(conditions)),xticklabels=[c.replace('_','\n') for c in conditions],ylim=(0,105),ylabel='Timely complete sets (%)',title='Cloud queue' if domain.startswith('cloud') else 'J1 traffic')
        ax.tick_params(axis='x',labelsize=7);ax.grid(axis='y',alpha=.2)
    axes[0][0].legend(fontsize=7,ncol=2)
    plt.rcParams['pdf.fonttype']=42
    fig.savefig(output/'cross_domain.pdf');fig.savefig(output/'cross_domain.png',dpi=150);plt.close(fig)
    seal(output,'COMPLETE')
    print(json.dumps({k:summary[k] for k in ('status','completed','production_epochs','trajectory_mismatch_groups','unauthorized_mutations','replayed_branches')}))


if __name__=='__main__':
    assert interval([.25]*6)['lower95']==.25
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();report(args.source,args.output)
