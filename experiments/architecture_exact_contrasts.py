"""Exact-count bootstrap endpoints avoid declaring float roundoff positive evidence."""
from fractions import Fraction
import argparse
import json
from pathlib import Path
import random
import shutil

from experiments.architecture_study import sha, write, seal


def contrast(counts, denominator):
    rng=random.Random(14981)
    samples=sorted(sum(rng.choices(counts,k=len(counts))) for _ in range(2000))
    scale=len(counts)*denominator
    mean=Fraction(sum(counts),scale)
    low,high=Fraction(samples[49],scale),Fraction(samples[1949],scale)
    return dict(mean=float(mean),lower95=float(low),upper95=float(high),
                lower95_exact=str(low),upper95_exact=str(high),
                predeclared_local_criterion=bool(mean>=Fraction(5,100) and low>0))


def run(source,output):
    report=json.loads((source/'summary.json').read_text())
    archive=json.loads((source/'archive.json').read_text())
    for name,h in archive['sha256'].items():
        if sha(source/name)!=h:raise ValueError('report archive changed')
    records=json.loads((source/'run-metrics.json').read_text())
    denominators={r['metrics']['epochs'] for r in records}
    if denominators!={25}:raise ValueError('exact paired method requires common 25-epoch denominator')
    output.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(__file__,output/'method.py')
    corrected=[]
    for row in report['paired']:
        counts=[]
        for value in row['comparator_minus_fifo']['seed_values']:
            count=round(value*25)
            if abs(count/25-value)>1e-12:raise ValueError('not an integer-count difference')
            counts.append(count)
        corrected.append({k:row[k] for k in ('domain','cell','policy','n_paired_seeds')} | contrast(counts,25))
    result=dict(status='verified exact-count arithmetic correction; no data or threshold changed',
                source_report_sha256=sha(source/'summary.json'),method_sha256=sha(__file__),paired=corrected,
                reason='Cloud normal whole-set float lower endpoint 1.85e-17 is exactly zero; do not treat roundoff as positive evidence.',
                limitations='Six seeds; cellwise descriptive bootstrap; no multiplicity/equivalence claim.')
    write(output/'contrasts.json',result);seal(output,'COMPLETE')
    print(json.dumps([r for r in corrected if r['predeclared_local_criterion']]))


if __name__=='__main__':
    assert contrast([0]*6,25)['lower95_exact']=='0'
    assert contrast([0]*6,25)['predeclared_local_criterion'] is False
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();run(args.source,args.output)
