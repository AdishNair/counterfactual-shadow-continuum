"""Verify the permitted numeric and presentation changes in the narrow pass."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from verify_revision import NUMBERS, LEAKS, expanded, contexts


def verify(original, paper, derived, output):
    output.mkdir(parents=True, exist_ok=False)
    old, new = expanded(original/"main.tex"), expanded(paper/"main.tex")
    a, b = Counter(NUMBERS.findall(old)), Counter(NUMBERS.findall(new))
    before = original.joinpath("main.tex").read_text()
    after = paper.joinpath("main.tex").read_text()
    assert re.search(r"\\title\{[^\n]+", before)[0] == re.search(r"\\title\{[^\n]+", after)[0]
    disclosure = lambda s: s.split(r"\section*{AI Tool Usage}")[1].split(r"\bibliographystyle")[0]
    assert disclosure(before) == disclosure(after)
    assert (original/"references.bib").read_bytes() == (paper/"references.bib").read_bytes()
    for name in ("containment_results.tex", "execution_modes.tex", "scenario_results.tex", "simulator_results.tex"):
        assert NUMBERS.findall((original/name).read_text()) == NUMBERS.findall((paper/name).read_text()), name
    seed_values = lambda p: re.findall(r"^\d+\s*&\s*([\d.]+)", p.read_text(), re.M)
    raw, shown = seed_values(original/"seed_differences.tex"), seed_values(paper/"seed_differences.tex")
    assert shown == [f"{float(v):.3f}" for v in raw] and len(raw) == 6
    data = json.loads(derived.read_text())
    allowable = set(shown) | {"64", "0.031"}
    for row in data["cells"]:
        allowable |= {str(row[key]) for key in ("scheduler_dropped", "failed", "model_late", "late_missing_model_stamp")}
    assert not (set(b)-set(a))-allowable, (set(b)-set(a))-allowable
    assert set(a)-set(b) <= set(raw), set(a)-set(b)
    citations = lambda s: {x for match in re.findall(r"\\cite\{([^}]+)\}",s) for x in match.split(",")}
    assert citations(old) == citations(new)
    labels = re.findall(r"\\label\{([^}]+)\}",new)
    refs = re.findall(r"\\ref\{([^}]+)\}",new)
    assert len(labels) == len(set(labels)) and not set(refs)-set(labels)
    for env in ("figure", "table"):
        for block in re.findall(r"\\begin\{"+env+r"\*?\}.*?\\end\{"+env+r"\*?\}",new,re.S):
            label = re.search(r"\\label\{([^}]+)\}",block)
            assert label and label[1] in refs
    changed = {}
    for token in sorted(set(a-b)|set(b-a)):
        changed[token] = dict(before=a[token],after=b[token],removed=(a-b)[token],added=(b-a)[token],
                             original_context=contexts(old,token),revised_context=contexts(new,token))
    report = dict(original_sha256=hashlib.sha256((original/"main.tex").read_bytes()).hexdigest(),
                  revised_sha256=hashlib.sha256((paper/"main.tex").read_bytes()).hexdigest(),
                  numeric_tokens_before=sum(a.values()),numeric_tokens_after=sum(b.values()),
                  changed_tokens=changed,unique_removed=sorted(set(a)-set(b)),unique_added=sorted(set(b)-set(a)),
                  rounding=list(zip(raw,shown)),title_unchanged=True,disclosure_unchanged=True,
                  existing_table_values_unchanged=True,bibliography_unchanged=True,
                  citation_keys_unchanged=True,all_figures_tables_cited=True,
                  internal_matches=[dict(match=m[0],context=new[max(0,m.start()-35):m.end()+50]) for m in LEAKS.finditer(new)])
    (output/"numeric-diff.json").write_text(json.dumps(report,indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original",type=Path,required=True)
    parser.add_argument("--paper",type=Path,required=True)
    parser.add_argument("--derived",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    result = verify(args.original,args.paper,args.derived,args.output)
    print(json.dumps({k:v for k,v in result.items() if k!='changed_tokens'},indent=2))
