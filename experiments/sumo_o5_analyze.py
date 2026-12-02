"""Deterministic whole-seed analysis of immutable O5 SUMO records."""
import argparse
import itertools
import json
from pathlib import Path
import random
import statistics

from csc.contracts import ACTIONS
from experiments.sumo_o5 import MODES, records, seal, sha, verify_archive, write


def interval(values):
    if len(values) < 2:
        raise ValueError("seed interval requires replication")
    rng = random.Random(91917)
    means = sorted(statistics.mean(rng.choices(values, k=len(values))) for _ in range(2000))
    return {"mean": statistics.mean(values), "lower95": means[49], "upper95": means[1949], "seed_values": values}


def score(predictions, references, production_action):
    errors = {p["action"]: abs(p["metrics"]["mean_queue"] - references[p["action"]]["metrics"]["mean_queue"]) for p in predictions}
    alternative = [e for a, e in errors.items() if a != production_action]
    result = {"mirror_error": errors.get(production_action), "alternative_mae": statistics.mean(alternative) if alternative else None}
    if set(errors) == set(ACTIONS):
        best = min(predictions, key=lambda p: (p["metrics"]["mean_queue"], ACTIONS.index(p["action"])))["action"]
        optimum = min(r["metrics"]["mean_queue"] for r in references.values())
        regret = references[best]["metrics"]["mean_queue"] - optimum
        result.update(ranking_agreement=int(regret <= 1e-9), simulated_regret=regret)
    return result


def analyze(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    status = "failed"
    try:
        if verify_archive(source)["status"] != "passed":
            raise ValueError("evaluation archive did not pass")
        settings = json.loads((source / "configuration.json").read_text())["settings"]
        expected = set(itertools.product(settings["seeds"], settings["scenarios"], settings["horizons"], settings["policies"], settings["modes"]))
        entries = records(source)
        keys = [(e["seed"], e["scenario"], e["horizon"], e["policy"], e["mode"]) for e in entries]
        assert len(keys) == len(set(keys)) and set(keys) == expected, "missing/duplicate/factor coverage"
        rows, scored = [], []
        trajectory = {}
        for e in entries:
            path = source / e["path"]
            row = json.loads(path.read_text())
            refs = json.loads((path.parent / f"references-{e['horizon']}.json").read_text())
            key = tuple(e[k] for k in ("seed", "scenario", "horizon", "policy"))
            trace = row["production_trace_sha256"]
            assert trajectory.setdefault(key, trace) == trace
            assert row["complete"] and len(row["gateway_audit"]) == 1 and row["gateway_audit"][0]["result"] == "ALLOWED"
            rows.append({**{k: e[k] for k in ("seed", "scenario", "horizon", "policy", "mode")},
                         "K": row["K"], "mirror_count": row["mirror_count"], "commit_latency_ms": row["commit_latency_ms"],
                         "production_window_wall_ms": row["production_window_wall_ms"], "total_wall_ms": row["total_wall_ms"],
                         "policy_decision_latency_ms": row["policy_decision_latency_ms"], "harness_peak_rss_bytes": row["harness_peak_rss_bytes"],
                         "production_mean_queue": row["production_metrics"]["mean_queue"], "complete": row["complete"],
                         **score(row["predictions"], refs, row["production_action"])})
            if e["mode"] == "csc_sync":
                envelope = json.loads((path.parent / "observations-and-anchor.json").read_text())["anchor"]
                initial = json.loads(envelope["payload"])["state"]
                persistence = [{"action": a, "metrics": {"mean_queue": initial["queue_ns"] + initial["queue_ew"]}} for a in ACTIONS]
                scored.append({**{k: e[k] for k in ("seed", "scenario", "horizon", "policy")},
                               "fluid": score(row["predictions"], refs, row["production_action"]),
                               "persistence": score(persistence, refs, row["production_action"]),
                               "mismatch": score(row["mismatched_predictions"], refs, row["production_action"])})
        seed_ids = sorted(settings["seeds"])
        estimates = {}
        for model in ("fluid", "persistence", "mismatch"):
            estimates[model] = {metric: interval([statistics.mean(r[model][metric] for r in scored if r["seed"] == s) for s in seed_ids])
                                for metric in ("alternative_mae", "mirror_error", "ranking_agreement", "simulated_regret")}
        reduction = [statistics.mean(r["persistence"]["alternative_mae"] - r["fluid"]["alternative_mae"] for r in scored if r["seed"] == s) for s in seed_ids]
        paired = interval(reduction)
        relative = paired["mean"] / estimates["persistence"]["alternative_mae"]["mean"] if estimates["persistence"]["alternative_mae"]["mean"] else None
        supported = relative is not None and relative >= .2 and paired["lower95"] > 0
        modes = {mode: {metric: interval([statistics.mean(r[metric] for r in rows if r["seed"] == s and r["mode"] == mode) for s in seed_ids])
                        for metric in ("policy_decision_latency_ms", "commit_latency_ms", "total_wall_ms", "production_window_wall_ms")} for mode in MODES}
        conditions = []
        for scenario, horizon in itertools.product(settings["scenarios"], settings["horizons"]):
            for model in ("fluid", "persistence", "mismatch"):
                subset = [r for r in scored if r["scenario"] == scenario and r["horizon"] == horizon]
                conditions.append({"scenario": scenario, "horizon": horizon, "model": model,
                                   **{metric: interval([statistics.mean(r[model][metric] for r in subset if r["seed"] == s) for s in seed_ids])
                                      for metric in ("alternative_mae", "mirror_error", "ranking_agreement", "simulated_regret")}})
        summary = {"archive": str(source), "archive_manifest_sha256": sha(source / "manifest.json"), "seed_count": len(seed_ids),
                   "mode_executions": len(rows), "policy_horizon_windows": len(scored), "complete": sum(r["complete"] for r in rows),
                   "failed": 0, "excluded": 0, "estimates": estimates, "modes": modes, "conditions": conditions,
                   "harness_lifetime_peak_rss_bytes": max(r["harness_peak_rss_bytes"] or 0 for r in rows),
                   "paired_persistence_minus_fluid_mae": paired, "relative_mae_reduction": relative,
                   "RQ1": "supported within frozen simulator conditions" if supported else "not supported",
                   "production_trajectory_pairs": len(trajectory), "trajectory_mode_mismatches": 0,
                   "limitations": ["n=6 seed clusters; percentile intervals are descriptive, not general safety guarantees.",
                                   "No predictive uncertainty, abstention or physical causal validation.",
                                   "No promotion or learning; Decision D unchanged."]}
        write(output / "summary.json", summary)
        write(output / "mode-metrics.json", rows)
        write(output / "prediction-metrics.json", scored)
        with (output / "results-table.tex").open("x", encoding="utf-8") as f:
            f.write("% Generated from immutable O5 archive; whole-seed bootstrap intervals.\n")
            f.write("\\begin{table}[t]\n\\caption{O5 SUMO reference results (six seed clusters).}\n\\label{tab:sumo-results}\n\\centering\n\\begin{tabular}{lrrr}\n\\toprule\nModel & Alt. MAE & Rank & Regret \\\\\n\\midrule\n")
            for model, title in (("fluid", "Calibrated fluid"), ("persistence", "Persistence"), ("mismatch", "Rate mismatch")):
                v = estimates[model]
                f.write(f"{title} & {v['alternative_mae']['mean']:.3f} & {v['ranking_agreement']['mean']:.3f} & {v['simulated_regret']['mean']:.3f} \\\\\n")
            f.write("\\bottomrule\n\\end{tabular}\n\\end{table}\n")
        plots(output, summary)
        status = "passed"
        return summary
    finally:
        seal(output, status)


def plots(output, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), layout="constrained")
    for model, label, colour in (("fluid", "Calibrated fluid", "#2468a2"), ("persistence", "Persistence", "#666666"), ("mismatch", "Rate mismatch", "#bd6326")):
        for ax, metric, ylabel in ((axes[0], "alternative_mae", "Alternative queue MAE (vehicles)"), (axes[1], "simulated_regret", "Simulation-derived regret (vehicles)")):
            x, y, low, high = [], [], [], []
            for horizon in (20, 40):
                # Preserve seed clustering within each horizon, including both policies.
                data = json.loads((output / "prediction-metrics.json").read_text())
                seeds = sorted({r["seed"] for r in data})
                ci = interval([statistics.mean(r[model][metric] for r in data if r["seed"] == s and r["horizon"] == horizon) for s in seeds])
                x.append(horizon); y.append(ci["mean"]); low.append(ci["mean"] - ci["lower95"]); high.append(ci["upper95"] - ci["mean"])
            ax.errorbar(x, y, yerr=[low, high], marker="o", capsize=3, label=label, color=colour)
            ax.set(xlabel="Horizon (s)", ylabel=ylabel, xticks=[20, 40]); ax.grid(alpha=.2)
    axes[0].legend(fontsize=8)
    fig.savefig(output / "sumo-reference-results.pdf")
    fig.savefig(output / "sumo-reference-results.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    summary = analyze(args.source, args.output)
    print(json.dumps({k: summary[k] for k in ("mode_executions", "seed_count", "estimates", "RQ1", "relative_mae_reduction")}))
