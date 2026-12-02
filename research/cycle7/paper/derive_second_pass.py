"""Read-only branch accounting and supplementary sign check for the article."""
from collections import defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def derive(archive, seed_table, output):
    output.mkdir(parents=True, exist_ok=False)
    registry = json.loads((archive/"preregistration.json").read_text())
    cells, provenance, runs = defaultdict(list), {}, 0
    for row in registry["registry"]:
        if row["kind"] == "continuous":
            continue
        directory = archive/"runs"/row["run_id"]
        config = registry["configs"][row["run_id"]]
        warmup, duration = config["warmup_epochs"], config["duration_epochs"]
        journal = directory/"epoch_journal.jsonl"
        lifecycle = directory/"lifecycle.jsonl"
        deadlines = {}
        for line in journal.open():
            event = json.loads(line)
            if event.get("status") == "PRODUCTION_COMMITTED":
                epoch = event["epoch"]
                assert epoch not in deadlines
                deadlines[epoch] = event["deadline_monotonic_s"]
                assert abs(event["deadline_monotonic_s"]-event["committed_monotonic_s"]-config["shadow_result_deadline_s"]) < 1e-7
        groups = {key: set() for key in ("scheduler_dropped", "failed", "model_late", "late_receipts", "late_missing_model_stamp")}
        for line in lifecycle.open():
            event = json.loads(line)
            epoch, branch = event.get("epoch", -1), event.get("branch_id")
            if not warmup <= epoch < duration or not branch:
                continue
            key = (epoch, branch)
            if event["status"] == "DROPPED" and event.get("reason") == "scheduler_capacity":
                groups["scheduler_dropped"].add(key)
            if event["status"] == "FAILED":
                groups["failed"].add(key)
            runtime = event.get("worker_runtime", {})
            stamp = runtime.get("model_completed_monotonic_s")
            if stamp is not None:
                assert epoch in deadlines
                if stamp > deadlines[epoch]:
                    groups["model_late"].add(key)
            if event["status"] == "LATE":
                groups["late_receipts"].add(key)
                if stamp is None:
                    groups["late_missing_model_stamp"].add(key)
        value = {k: len(v) for k, v in groups.items()}
        value.update(run_id=row["run_id"], warmup_excluded=warmup, epoch_stop=duration)
        cells[(row["kind"], row["mode"], row["condition"])].append(value)
        provenance[row["run_id"]] = {"lifecycle_sha256": sha(lifecycle), "journal_sha256": sha(journal)}
        runs += 1
    assert runs == 69 and all(len(values) == 3 for values in cells.values())
    results = []
    for (kind, mode, condition), values in sorted(cells.items()):
        results.append(dict(kind=kind, mode=mode, condition=condition, runs=values,
                            **{key: sum(v[key] for v in values) for key in groups}))
    seed_text = seed_table.read_text()
    seeds = [float(value) for value in re.findall(r"^\d+\s*&\s*([\d.]+)", seed_text, re.M)]
    assert len(seeds) == 6 and all(v > 0 for v in seeds)
    one = Fraction(1, 2**len(seeds))
    two = 2*one
    assert one == Fraction(1, 64) and two == Fraction(2, 64)
    data = dict(cells=results, run_count=runs, prerequisite_sha256=sha(archive/"preregistration.json"), raw_input_hashes=provenance,
                sign_test={"input_values": seeds, "input_sha256": sha(seed_table), "positive": len(seeds), "one_sided": "1/64", "two_sided": "2/64", "two_sided_display": f"{float(two):.3f}"},
                method="Unique (epoch,branch) per run, warmup excluded; scheduler_capacity DROPPED and FAILED ledger events; model completion stamp strictly after committed deadline. LATE receipts without model stamp remain unclassified for completion time; counts are not a partition and no failure cause is inferred.")
    (output/"derived-counts.json").write_text(json.dumps(data, indent=2))
    labels = {"normal": "Normal", "cpu": "CPU", "memory": "Memory", "storage": "Storage", "delay120": "120-ms delay", "delay400": "400-ms delay", "capacity1": "One slot", "control": "Store: control", "preappend": "Store: preappend", "temporary": "Store: temporary", "sustained": "Store: sustained", "torn": "Store: torn"}
    table = r'''\begin{table}[t]
\caption{Derived E1 Branch Counts, Summed Across Three Existing Runs per Cell After Warmup}
\label{tab:branch-accounting}
\centering
\setlength{\tabcolsep}{3pt}
\begin{tabular}{@{}rlrrrr@{}}
\toprule
$K$ & Condition & $D$ & $F$ & $L$ & $U$ \\
\midrule
'''
    for r in results:
        k = {"k0": 0, "warm1": 1, "warm2": 2}[r["mode"]]
        table += f"{k} & {labels[r['condition']]} & {r['scheduler_dropped']} & {r['failed']} & {r['model_late']} & {r['late_missing_model_stamp']} " + r"\\" + "\n"
    table += r'''\bottomrule
\end{tabular}
\end{table}
'''
    (output/"branch_accounting.tex").write_text(table)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--seed-table", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    derive(args.archive, args.seed_table, args.output)
