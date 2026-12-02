"""Post-hoc mirror diagnostics; never treat same-window errors as future signals."""
import argparse
from collections import defaultdict
import itertools
import json
import math
from pathlib import Path
import random
import statistics

from experiments.sumo_o5 import records, verify_archive, sha, seal, write
from experiments.sumo_o5_analyze import score


def correlation(x, y):
    if len(x) < 3:
        return None
    mx, my = statistics.mean(x), statistics.mean(y)
    dx, dy = [v - mx for v in x], [v - my for v in y]
    denominator = math.sqrt(sum(v*v for v in dx) * sum(v*v for v in dy))
    return sum(a*b for a, b in zip(dx, dy)) / denominator if denominator else None


def ranks(values):
    result = [0.] * len(values)
    ordered = sorted(range(len(values)), key=values.__getitem__)
    start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and values[ordered[start]] == values[ordered[end]]:
            end += 1
        for i in ordered[start:end]:
            result[i] = (start + end - 1) / 2
        start = end
    return result


def associations(rows, target):
    x, y = [r["mirror_error"] for r in rows], [r[target] for r in rows]
    return {"pearson": correlation(x, y), "spearman": correlation(ranks(x), ranks(y))}


def analyze(source, output):
    source, output = Path(source), Path(output)
    output.mkdir(parents=True, exist_ok=False)
    status = "failed"
    try:
        if verify_archive(source)["status"] != "passed":
            raise ValueError("historical archive did not pass")
        rows = []
        for entry in records(source):
            if entry["mode"] != "csc_sync":
                continue
            path = source / entry["path"]
            record = json.loads(path.read_text())
            reference = json.loads((path.parent / f"references-{entry['horizon']}.json").read_text())
            values = score(record["predictions"], reference, record["production_action"])
            rows.append({**{k: entry[k] for k in ("seed", "scenario", "horizon", "policy")}, **values,
                         "ranking_failure": 1-values["ranking_agreement"]})
        seeds = sorted({r["seed"] for r in rows})
        assert len(rows) == 144 and len(seeds) == 6
        targets = ("alternative_mae", "ranking_failure", "simulated_regret")
        rng = random.Random(110111)
        summary = {"classification": "historical retrospective exploratory; no prospective claim",
                   "source": str(source.resolve()), "manifest_sha256": sha(source / "manifest.json"),
                   "analysis_sha256": sha(__file__), "seed_count": len(seeds), "windows": len(rows),
                   "associations": {t: associations(rows, t) for t in targets}, "seed_bootstrap": {}}
        for target in targets:
            samples = []
            for _ in range(2000):
                subset = [r for seed in rng.choices(seeds, k=len(seeds)) for r in rows if r["seed"] == seed]
                value = associations(subset, target)["spearman"]
                if value is not None:
                    samples.append(value)
            samples.sort()
            summary["seed_bootstrap"][target] = {"lower95": samples[int(.025*len(samples))],
                                                   "upper95": samples[min(len(samples)-1, int(.975*len(samples)))],
                                                   "valid_replicates": len(samples)} if samples else None
        summary["by_horizon"] = {str(h): {t: associations([r for r in rows if r["horizon"] == h], t) for t in targets}
                                 for h in sorted({r["horizon"] for r in rows})}
        summary["by_scenario"] = {s: {t: associations([r for r in rows if r["scenario"] == s], t) for t in targets}
                                  for s in sorted({r["scenario"] for r in rows})}
        # A context-only score uses other seeds, with no current error in its input.
        for r in rows:
            other = [v for v in rows if v["seed"] != r["seed"] and
                     all(v[k] == r[k] for k in ("scenario", "horizon", "policy"))]
            r["context_only"] = statistics.mean(v["alternative_mae"] for v in other)
        summary["context_only_pearson"] = correlation([r["context_only"] for r in rows], [r["alternative_mae"] for r in rows])
        # Exhaustive permutation of seed-block mirror signals within each context.
        lookup = {(r["seed"], r["scenario"], r["horizon"], r["policy"]): r["mirror_error"] for r in rows}
        null = []
        for permutation in itertools.permutations(seeds):
            mapping = dict(zip(seeds, permutation))
            x = [lookup[(mapping[r["seed"]], r["scenario"], r["horizon"], r["policy"])] for r in rows]
            null.append(correlation(ranks(x), ranks([r["alternative_mae"] for r in rows])))
        observed = summary["associations"]["alternative_mae"]["spearman"]
        summary["context_preserving_seed_shuffle"] = {"permutations": len(null),
            "mean_spearman": statistics.mean(v for v in null if v is not None),
            "fraction_at_least_observed": sum(v is not None and v >= observed for v in null) / len(null)}
        curves = {}
        for signal in ("mirror_error", "context_only"):
            ordered = sorted(rows, key=lambda r: (r[signal], r["seed"], r["scenario"], r["horizon"], r["policy"]))
            curves[signal] = [{"coverage": q, "alternative_mae": statistics.mean(r["alternative_mae"] for r in ordered[:int(q*len(rows))]),
                              "ranking_failure": statistics.mean(r["ranking_failure"] for r in ordered[:int(q*len(rows))])}
                             for q in (.25, .5, .75, 1.)]
        summary["diagnostic_risk_coverage"] = curves
        summary["limitations"] = ["Same-window mirror errors are unavailable before the decision.",
            "Only six independent seeds; seed bootstrap intervals are descriptive.",
            "Policies share action references; seed clustering preserves this dependence.",
            "Independent scenario windows provide no justified chronological mirror history.",
            "No confirmatory hypothesis test or trust/promotion authorization."]
        write(output / "summary.json", summary)
        write(output / "windows.json", rows)
        status = "passed"
        return summary
    finally:
        seal(output, status)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.source, args.output)
    print(json.dumps({k: result[k] for k in ("windows", "associations", "seed_bootstrap", "context_only_pearson", "context_preserving_seed_shuffle")}))
