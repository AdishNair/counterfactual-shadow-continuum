"""Export checked O5 tables/figures into the existing IEEE manuscript."""
import argparse
import json
from pathlib import Path

from experiments.sumo_o5 import MODES, ROOT, sha, verify_archive, write


def export(analysis):
    analysis = Path(analysis).resolve()
    assert verify_archive(analysis)["status"] == "passed"
    summary = json.loads((analysis / "summary.json").read_text())
    assert summary["mode_executions"] == summary["complete"] == 864
    assert summary["seed_count"] == 6 and summary["trajectory_mode_mismatches"] == 0
    rows = json.loads((analysis / "mode-metrics.json").read_text())
    paper = ROOT / "research/cycle7/paper"
    produced = {}

    def put(relative, data):
        target = paper / relative
        if target.exists():
            assert target.read_bytes() == data, "refusing to overwrite a changed manuscript asset"
        else:
            with target.open("xb") as handle:
                handle.write(data)
        produced[relative] = sha(target)

    for source, target in (("results-table.tex", "o5_results_table.tex"),
                           ("sumo-reference-results.pdf", "figures/fig6_sumo_reference.pdf"),
                           ("sumo-reference-results.png", "figures/fig6_sumo_reference.png")):
        put(target, (analysis / source).read_bytes())
    table = [r"\begin{table}[t]", r"\caption{Paired O5 execution modes: 144 windows each.}", r"\label{tab:sumo-modes}",
             r"\centering", r"\begin{tabular}{lrrrr}", r"\toprule", r"Mode & $K$ & Mirrors & Pred. & Commit ms \\", r"\midrule"]
    titles = ("Production", "One shadow", "Mirror", "Alternatives", "CSC sync", "CSC async")
    for mode, title in zip(MODES, titles):
        subset = [r for r in rows if r["mode"] == mode]
        assert len(subset) == 144 and all(r["complete"] for r in subset)
        k, m = subset[0]["K"], subset[0]["mirror_count"]
        table.append(f"{title} & {k} & {m} & {144 * (k + m)} & {summary['modes'][mode]['commit_latency_ms']['mean']:.3f} " + r"\\")
    table.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    put("o5_modes_table.tex", ("\n".join(table) + "\n").encode())
    table = [r"\begin{table}[t]", r"\caption{Alternative queue MAE by condition (vehicles).}", r"\label{tab:sumo-conditions}",
             r"\centering", r"\begin{tabular}{lrrrr}", r"\toprule", r"Demand & $H$ (s) & Fluid & Persist. & Mismatch \\", r"\midrule"]
    conditions = summary["conditions"]
    for scenario in ("low", "moderate", "high", "asymmetric", "change", "restriction"):
        for horizon in (20, 40):
            values = [next(c for c in conditions if c["scenario"] == scenario and c["horizon"] == horizon and c["model"] == model)["alternative_mae"]["mean"]
                      for model in ("fluid", "persistence", "mismatch")]
            table.append(f"{scenario.capitalize()} & {horizon} & " + " & ".join(f"{v:.3f}" for v in values) + r" \\")
    table.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    put("o5_conditions_table.tex", ("\n".join(table) + "\n").encode())
    write(ROOT / "research/cycle7/o5/paper-export.json", {"analysis": str(analysis), "analysis_manifest_sha256": sha(analysis / "manifest.json"),
          "exporter_sha256": sha(__file__), "paper_asset_sha256": produced})
    return produced


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", required=True, type=Path)
    print(json.dumps(export(parser.parse_args().analysis), indent=2))
