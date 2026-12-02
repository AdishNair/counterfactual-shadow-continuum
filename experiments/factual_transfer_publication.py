"""Export manuscript numbers/figures from sealed analyses; no model fitting."""
import argparse
import json
from pathlib import Path
import shutil
import statistics

from experiments.sumo_o5 import sha,write,seal


def checked(path):
    manifest=json.loads((path/'manifest.json').read_text(encoding='utf-8'))
    if manifest['status'] not in ('passed','COMPLETE'):raise ValueError('uncompleted evidence: '+str(path))
    for name,h in manifest['sha256'].items():
        if sha(path/name)!=h:raise ValueError('analysis changed: '+name)
    return manifest


def number(value):
    return 'undefined' if value is None else f'{value:.3f}'


def blocked_export(diagnosis,old_analysis,development,verification,output,paper):
    """No partial confirmation outcomes are loaded or plotted."""
    output.mkdir(parents=True,exist_ok=False)
    for p in (diagnosis,old_analysis,development,verification):checked(p)
    diag=json.loads((diagnosis/'diagnosis.json').read_text(encoding='utf-8'))
    dev=json.loads((development/'development.json').read_text(encoding='utf-8'))
    verified=json.loads((verification/'verification.json').read_text(encoding='utf-8'))
    if verified['verification']!='PARTIAL_NOT_CONFIRMATORY':raise ValueError('unexpected confirmation disposition')
    decisions=json.loads((old_analysis/'decisions.json').read_text(encoding='utf-8'))
    names=tuple(diag['conditions']);pred=[];bounds=[];counts=[]
    tex=['% Generated from completed frozen study and exploratory diagnostics; no partial confirmation effects.',
         '\\begin{table}[t]','\\caption{Exploratory diagnosis on 72 held-out windows per setting (24 paired episode units). All positive candidates fail the full bound. The normalized quantile is dimensionless; other cells are counts.}',
         '\\label{tab:zero-diagnosis}','\\centering','\\setlength{\\tabcolsep}{3pt}',
         '\\begin{tabular}{@{}lrrrr@{}}','\\toprule','Setting & Positive top & Harmful top & Blocked & Quantile \\\\','\\midrule']
    for name in names:
        d=diag['conditions'][name];g=d['test']['gate'];p=d['test']['learned']
        tex.append(name.replace('_',' ')+' & '+str(p['positive_top_alternative'])+' & '+str(p['harmful_positive_top_alternative'])+' & '+str(g['positive_blocked'])+'/'+str(g['positive_candidates'])+' & '+number(d['calibration']['gate_quantiles']['full']['bound'])+' \\\\')
        candidates=[c for r in decisions if r['condition']==name and r['method']=='full' and r['row_id'].startswith('test-')
                    for c in r['certificate']['candidates'] if c['predicted_advantage']>0]
        pred.append(statistics.median(c['predicted_advantage'] for c in candidates));bounds.append(statistics.median(c['bound'] for c in candidates));counts.append(len(candidates))
    tex+=['\\bottomrule','\\end{tabular}','\\end{table}',
          '\\begin{table}[t]','\\caption{Development-only factor validation: 8 independent episodes, 24 windows. Raw model MAE in vehicles. Low/high are deviations from an analytical baseline, not known physical parameters.}',
          '\\label{tab:development-factors}','\\centering','\\begin{tabular}{@{}lrr@{}}','\\toprule','Setting & Factual MAE & Differential MAE \\\\','\\midrule']
    for name,v in dev['factor_checks']['measured'].items():tex.append(name.replace('_',' ')+' & '+number(v['factual_mae'])+' & '+number(v['differential_mae'])+' \\\\')
    tex+=['\\bottomrule','\\end{tabular}','\\end{table}']
    (output/'factual_transfer_results.tex').write_text('\n'.join(tex)+'\n',encoding='utf-8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':8,'pdf.fonttype':42,'ps.fonttype':42,'font.family':'DejaVu Sans'})
    fig,ax=plt.subplots(figsize=(3.4,2.4),layout='constrained');x=list(range(len(names)))
    ax.bar([i-.18 for i in x],pred,.36,label='Positive advantage',color='#237a57')
    ax.bar([i+.18 for i in x],bounds,.36,label='Bound, same candidates',color='#b55239')
    ax.set(xticks=x,xticklabels=[n.replace('_','\n')+f'\nn={k}' for n,k in zip(names,counts)],ylabel='Median utility difference (vehicles)')
    ax.legend(fontsize=7);fig.savefig(output/'factual_transfer_zero_coverage.pdf');fig.savefig(output/'factual_transfer_zero_coverage.png',dpi=180);plt.close(fig)
    write(output/'export.json',dict(status='blocked-confirmation; completed-study evidence only',
        input_manifest_sha256={str(p):sha(p/'manifest.json') for p in (diagnosis,old_analysis,development,verification)},
        verified_partial_counts=verified,development=dev,exporter_sha256=sha(Path(__file__)),
        plotted_positive_advantage_medians=pred,plotted_bound_medians=bounds))
    seal(output,'passed',None)
    if paper:
        shutil.copyfile(output/'factual_transfer_results.tex',paper/'factual_transfer_results.tex')
        shutil.copyfile(output/'factual_transfer_zero_coverage.pdf',paper/'figures/factual_transfer_zero_coverage.pdf')
    print(json.dumps(dict(exported=str(output),confirmation='BLOCKED',partial_outcomes_used=False)))


def export(analysis,diagnosis,old_analysis,output,paper=None):
    output.mkdir(parents=True,exist_ok=False)
    for p in (analysis,diagnosis,old_analysis):checked(p)
    summary=json.loads((analysis/'summary.json').read_text(encoding='utf-8'))
    if summary['status']!='COMPLETE':raise ValueError('confirmation incomplete')
    if any(summary['primary'][s]['independent_episodes']!=32 or summary['opportunity'][s]['eligible']!=96 for s in ('test','shift')):
        raise ValueError('publication table replication/denominator mismatch')
    diag=json.loads((diagnosis/'diagnosis.json').read_text(encoding='utf-8'))
    decisions=json.loads((old_analysis/'decisions.json').read_text(encoding='utf-8'))
    advice=json.loads((analysis/'advice.json').read_text(encoding='utf-8'))
    conditions=('common_low','common_high','action_low','action_high')
    tex=['% Generated from immutable analyses; do not edit numeric cells.']
    for split in ('test','shift'):
        c=summary['primary'][split];suffix=split.title();ci=c['paired_episode_bootstrap_95']
        for name,value in [('Effect',c['effect_vehicles']),('Lower',ci[0]),('Upper',ci[1])]:
            tex.append('\\newcommand{\\Transfer'+name+suffix+'}{'+number(value)+'}')
        tex.append('\\newcommand{\\TransferOpportunity'+suffix+'}{'+str(summary['opportunity'][split]['strict_beneficial_opportunities'])+'}')
    tex+=['\\begin{table}[t]','\\caption{Held-out differential-error reliability MAE (vehicles); 32 independent episodes, paired settings. Cells are descriptive episode means.}',
          '\\label{tab:transfer-mae}','\\centering','\\setlength{\\tabcolsep}{3pt}','\\begin{tabular}{@{}lrrrr@{}}','\\toprule',
          'Setting & Action-aware & + mirror & Placebo & No distance \\\\','\\midrule']
    for c in conditions:
        v=summary['primary']['test']['condition_mae'][c]
        tex.append(c.replace('_',' ')+' & '+' & '.join(number(v[m]) for m in ('no_mirror','full','placebo','no_distance'))+' \\\\')
    tex+=['\\bottomrule','\\end{tabular}','\\end{table}',
          '\\begin{table}[t]','\\caption{Operational full-certificate advice. Denominator: 96 windows per cohort and setting. Harm/advice is undefined when advice count is zero.}',
          '\\label{tab:transfer-advice}','\\centering','\\begin{tabular}{@{}llrrr@{}}','\\toprule',
          'Setting & Cohort & Advised & Harm/advice & Net gain \\\\','\\midrule']
    for c in conditions:
        for split in ('test','shift'):
            v=advice[c+':'+split]['full']['overall']
            tex.append(c.replace('_',' ')+' & '+split+' & '+str(v['advised'])+' & '+number(v['harmful_per_advised'])+' & '+number(v['net_utility_vs_production'])+' \\\\')
    tex+=['\\bottomrule','\\end{tabular}','\\end{table}']
    (output/'factual_transfer_results.tex').write_text('\n'.join(tex)+'\n',encoding='utf-8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':8,'pdf.fonttype':42,'ps.fonttype':42,'font.family':'DejaVu Sans'})
    fig,ax=plt.subplots(figsize=(3.4,2.0),layout='constrained')
    for y,split in enumerate(('test','shift')):
        c=summary['primary'][split];v=c['effect_vehicles'];lo,hi=c['paired_episode_bootstrap_95']
        ax.errorbar(v,y,xerr=[[v-lo],[hi-v]],fmt='o',capsize=4,color='#1b4965')
    ax.axvline(0,color='gray',linewidth=.8);ax.axvline(.25,color='#9c4a1a',linestyle=':',linewidth=.8)
    ax.set(yticks=[0,1],yticklabels=['Held-out','Shifted'],xlabel='Common minus action-specific increment (vehicles)',ylim=(-.6,1.6))
    fig.savefig(output/'factual_transfer_contrast.pdf');fig.savefig(output/'factual_transfer_contrast.png',dpi=180);plt.close(fig)
    names=tuple(diag['conditions']);pred=[];bounds=[];counts=[]
    for name in names:
        candidates=[c for d in decisions if d['condition']==name and d['method']=='full' and d['row_id'].startswith('test-')
                    for c in d['certificate']['candidates'] if c['predicted_advantage']>0]
        pred.append(statistics.median(c['predicted_advantage'] for c in candidates))
        bounds.append(statistics.median(c['bound'] for c in candidates));counts.append(len(candidates))
    fig,ax=plt.subplots(figsize=(3.4,2.4),layout='constrained');x=list(range(len(names)))
    ax.bar([i-.18 for i in x],pred,.36,label='Positive advantage',color='#237a57')
    ax.bar([i+.18 for i in x],bounds,.36,label='Bound, same candidates',color='#b55239')
    ax.set(xticks=x,xticklabels=[n.replace('_','\n')+f'\nn={k}' for n,k in zip(names,counts)],ylabel='Median utility difference (vehicles)')
    ax.legend(fontsize=7);fig.savefig(output/'factual_transfer_zero_coverage.pdf');fig.savefig(output/'factual_transfer_zero_coverage.png',dpi=180);plt.close(fig)
    write(output/'export.json',dict(analysis_manifest_sha256=sha(analysis/'manifest.json'),
        diagnosis_manifest_sha256=sha(diagnosis/'manifest.json'),old_analysis_manifest_sha256=sha(old_analysis/'manifest.json'),
        exporter_sha256=sha(Path(__file__)),summary=summary))
    seal(output,'passed',None)
    if paper is not None:
        for name in ('factual_transfer_results.tex','factual_transfer_contrast.pdf','factual_transfer_zero_coverage.pdf'):
            destination=paper/name if name.endswith('.tex') else paper/'figures'/name
            shutil.copyfile(output/name,destination)
    print(json.dumps(dict(exported=str(output),paper=str(paper) if paper else None)))


if __name__=='__main__':
    assert number(None)=='undefined' and number(0.)=='0.000'
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('diagnosis','old-analysis','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('analysis','development','partial-verification','paper'):p.add_argument('--'+name,type=Path)
    a=p.parse_args()
    if a.analysis:export(a.analysis,a.diagnosis,a.old_analysis,a.output,a.paper)
    else:blocked_export(a.diagnosis,a.old_analysis,a.development,a.partial_verification,a.output,a.paper)
