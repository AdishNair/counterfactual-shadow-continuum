"""Frozen matched-budget cross-domain local execution, with no failed-run retries."""
import argparse
from collections import defaultdict
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import itertools
import json
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import traceback
import os
import sys
import time
from unittest.mock import patch

from csc.contracts import Config
from csc.domains import TRAFFIC, CLOUD
from csc.runner import run
from experiments.replay import replay
from csc.branches import MultiBranchScheduler

ROOT = Path(__file__).resolve().parents[1]
SEEDS = [73411, 73427, 73439, 73453, 73471, 73483]
CELLS = [
    dict(name="normal", workers=3, k=2, period=.04, delay=0, deadline=.3, capacity=12),
    dict(name="partial_capacity", workers=1, k=2, period=.04, delay=.03, deadline=.3, capacity=3),
    dict(name="overload", workers=3, k=2, period=.04, delay=.12, deadline=.3, capacity=12),
    dict(name="heterogeneous_deadlines", workers=1, k=2, period=.04, delay=.03, deadline=.3, capacity=12,
         deadline_pattern=[.3, .08, .15]),
    dict(name="k1_fast", workers=3, k=1, period=.02, delay=.03, deadline=.1, capacity=3),
    dict(name="short_deadline", workers=3, k=2, period=.04, delay=.12, deadline=.1, capacity=3),
]
POLICIES = ["mirror_first", "fifo", "edf", "complete_set"]
PROTOCOL = "research/operational/CSC_COMPARATIVE_PROTOCOL_V3.md"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, obj):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(obj, stream, sort_keys=True, indent=2, allow_nan=False)


def seal(output, status):
    write(output / "archive.json", {"status": status, "sha256": {
        str(p.relative_to(output)).replace("\\", "/"): sha(p)
        for p in sorted(output.rglob("*")) if p.is_file()}})


def source_names():
    return sorted([str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "csc").glob("*.py")] +
                  ["experiments/__init__.py", "experiments/architecture_study.py", "experiments/replay.py", "experiments/cycle6_campaign.py",
                   "experiments/cycle6_faults.py", "tests/__init__.py", "tests/test_async.py",
                   "tests/test_domains.py", "tests/test_architecture_study.py",
                   "tests/test_scheduler_discrimination.py", PROTOCOL])


def freeze(output):
    output.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for name in source_names():
        target = output / "source" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
        hashes[name] = sha(target)
    specification = {"frozen_at": datetime.now(timezone.utc).isoformat(), "seeds": SEEDS,
                     "protocol_version": 3, "supersedes": "csc-architecture-freeze-20261112-v2",
                     "cells": CELLS, "policies": POLICIES,
                     "domains": [TRAFFIC, CLOUD], "epochs": 30, "warmup": 5, "source_sha256": hashes,
                     "environment": {"python": platform.python_version(), "platform": platform.platform()},
                     "protocol_sha256": sha(ROOT / PROTOCOL)}
    write(output / "frozen.json", specification)
    seal(output, "FROZEN")
    return {"freeze": str(output), "sha256": sha(output / "frozen.json")}


def require_source(specification):
    mismatches = [name for name, expected in specification["source_sha256"].items() if sha(ROOT / name) != expected]
    if mismatches:
        raise ValueError("frozen source changed: " + ", ".join(mismatches))


def preflight(output):
    from experiments.cycle6_campaign import available_memory
    available = available_memory()
    disk = shutil.disk_usage(output).free
    if available is None or available < 2 * 1024**3 or disk < 2 * 1024**3:
        raise RuntimeError(f"resource preflight: available_memory_bytes={available}, free_disk_bytes={disk}; need 2 GiB each")
    return {"available_memory_bytes": available, "free_disk_bytes": disk}


def design(spec):
    tasks = []
    for domain, seed, cell, policy in itertools.product(spec["domains"], spec["seeds"], spec["cells"], spec["policies"]):
        tasks.append(dict(domain=domain, seed=seed, cell=cell, policy=policy, mode="csc",
                          submission_order="alternatives_first"))
    for domain, seed, mode in itertools.product(spec["domains"], spec["seeds"], ("production_only", "single_shadow", "alternatives_only")):
        tasks.append(dict(domain=domain, seed=seed, cell=spec["cells"][0], policy="fifo", mode=mode,
                          submission_order="alternatives_first"))
    random.Random(83119).shuffle(tasks)
    return tasks


def configuration(task, spec):
    cell = task["cell"]
    k, mirror = cell["k"], 1
    if task["mode"] == "production_only":
        k, mirror = 0, 0
    elif task["mode"] == "single_shadow":
        k, mirror = 1, 0
    elif task["mode"] == "alternatives_only":
        k, mirror = 2, 0
    return Config(domain_id=task["domain"], random_seed=task["seed"], duration_epochs=spec["epochs"],
                  warmup_epochs=spec["warmup"], horizon_ticks=6, execution_mode="asynchronous", worker_mode="warm",
                  shadow_count=k, mirror_count=mirror, max_shadow_slots=cell["workers"],
                  production_period_s=cell["period"], shadow_injected_delay_s=cell["delay"],
                  shadow_result_deadline_s=cell["deadline"], max_pending_shadow_tasks=cell["capacity"],
                  evidence_deadline_pattern_s=cell.get("deadline_pattern", []),
                  admission_policy=task["policy"]).validate()


def ordered_plan(original, order):
    def plan(self, *args, **kwargs):
        branches = original(self, *args, **kwargs)
        if order == "alternatives_first":
            return branches[:1] + sorted(branches[1:], key=lambda b: b.role == "MIRROR")
        if order != "mirror_first":
            raise ValueError("unsupported submission ordering")
        return branches
    return plan


def run_one(frozen, output, index):
    spec = json.loads((frozen / "frozen.json").read_text())
    require_source(spec)
    task = design(spec)[index]
    config = configuration(task, spec)
    with patch.object(MultiBranchScheduler, "plan", ordered_plan(MultiBranchScheduler.plan, task["submission_order"])):
        path, summary = run(config, output, f"run-{index:04d}")
    result = {"index": index, "run": path.name, **task, "summary": summary,
              "replay": replay(path), "metrics": reduce_run(path, config)}
    write(output / "control" / path.name / "result.json", result)


def reduce_run(path, config):
    cfr = path / "cfr.jsonl"
    records = [json.loads(line) for line in cfr.read_text().splitlines()] if cfr.exists() else []
    resource = [json.loads(line) for line in (path / "resource_metrics.jsonl").read_text().splitlines()]
    records = [r for r in records if r["epoch"] >= config.warmup_epochs]
    resource = [r for r in resource if r["epoch"] >= config.warmup_epochs]
    expected = config.duration_epochs - config.warmup_epochs
    if [r["epoch"] for r in resource] != list(range(config.warmup_epochs, config.duration_epochs)):
        raise ValueError("missing/duplicate production resource epochs")
    if len({r["epoch"] for r in records}) != len(records) or any(r["epoch"] >= config.duration_epochs for r in records):
        raise ValueError("duplicate/unplanned comparison epoch")
    complete = sum(r["evidence_completeness"] == "COMPLETE_COMPARISON" for r in records)
    measured_s = resource[-1]["epoch_started_monotonic_s"] - resource[0]["epoch_started_monotonic_s"] + config.production_period_s
    lifecycle = [json.loads(line) for line in (path / "lifecycle.jsonl").read_text().splitlines()]
    production_finished = next(r["monotonic_s"] for r in lifecycle if r["status"] == "PRODUCTION_FINISHED")
    shutdown_ms = next(r["shutdown_after_production_ms"] for r in lifecycle if r["status"] == "SHUTDOWN_COMPLETE")
    provisioned_s = production_finished + shutdown_ms / 1000 - resource[0]["epoch_started_monotonic_s"]
    branches = [b for r in records for b in r["branches"][1:]]
    return {"epochs": expected, "comparison_records": len(records), "missing_comparison_records": expected-len(records),
            "complete_sets": complete, "complete_fraction": complete / expected,
            "requested_k": config.shadow_count * expected, "admitted_k": sum(r["admitted_k"] for r in records),
            "completed_k": sum(r["completed_k"] for r in records),
            "complete_sets_per_production_second": complete / measured_s,
            "complete_sets_per_provisioned_slot_second": complete / (provisioned_s * config.max_shadow_slots),
            "measured_production_s": measured_s, "provisioned_including_drain_s": provisioned_s,
            "instrumented_model_cpu_ms": sum(b.get("runtime", {}).get("cpu_ms", 0) for b in branches),
            "model_cpu_observed_result_count": sum("cpu_ms" in b.get("runtime", {}) for b in branches),
            "maximum_rss_bytes": max((r["coordinator_rss_bytes"] or 0) for r in resource),
            "physical_high_water_tasks": max(r["physical_high_water_inflight_tasks"] for r in resource),
            "physical_high_water_bytes": max(r["physical_high_water_inflight_bytes"] for r in resource),
            "archive_bytes": sum(p.stat().st_size for p in path.iterdir() if p.is_file())}


def collect(frozen, output):
    frozen, output = frozen.resolve(), output.resolve()
    spec = json.loads((frozen / "frozen.json").read_text())
    archive = json.loads((frozen / "archive.json").read_text())
    if any(sha(frozen / n) != h for n, h in archive["sha256"].items()):
        raise ValueError("freeze/package integrity mismatch")
    require_source(spec)
    output.mkdir(parents=True, exist_ok=False)
    tasks = design(spec)
    write(output / "design.json", tasks)
    write(output / "identity.json", {"freeze": str(frozen.resolve()), "freeze_sha256": sha(frozen / "frozen.json")})
    status, completed = "FAILED", 0
    try:
        for index, task in enumerate(tasks):
            require_source(spec)
            facts = preflight(output)
            config = configuration(task, spec)
            run_id = f"run-{index:04d}"
            with (output / "attempts.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps({"index": index, "task": task, "preflight": facts}) + "\n")
            control = output / "control" / run_id
            control.mkdir(parents=True)
            command = [sys.executable, "-m", "experiments.architecture_study", "run-one", "--frozen", str(frozen),
                       "--output", str(output), "--index", str(index)]
            write(control / "command.json", {"argv": command, "cwd": str(frozen / "source"), "timeout_s": 120})
            samples, stopped = [], None
            with (control / "stdout.txt").open("x") as stdout, (control / "stderr.txt").open("x") as stderr:
                child = subprocess.Popen(command, cwd=frozen / "source", stdout=stdout, stderr=stderr,
                                         creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
                began = time.monotonic()
                from experiments.cycle6_campaign import available_memory, terminate_tree
                try:
                    while child.poll() is None:
                        available, disk = available_memory(), shutil.disk_usage(output).free
                        samples.append(dict(elapsed_s=time.monotonic()-began, available_memory_bytes=available, free_disk_bytes=disk))
                        if min(available, disk) < 2*1024**3 or time.monotonic()-began > 120:
                            stopped = "resource preflight: independent monitor below 2 GiB" if min(available,disk) < 2*1024**3 else "run timeout"
                            cleanup_errors = terminate_tree(child)
                            write(control / "stop.json", {"reason": stopped, "cleanup_errors": cleanup_errors})
                            break
                        time.sleep(.25)
                finally:
                    if child.poll() is None:
                        terminate_tree(child)
                    write(control / "monitor.json", samples)
            if stopped or child.returncode != 0:
                raise RuntimeError(stopped or f"run child exited {child.returncode}; see {control / 'stderr.txt'}")
            result = json.loads((control / "result.json").read_text())
            with (output / "index.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(result, sort_keys=True) + "\n")
            completed += 1
            if completed % 12 == 0:
                print(json.dumps({"completed": completed, "planned": len(tasks)}), flush=True)
        require_source(spec)
        status = "COMPLETE"
    except Exception as exc:
        status = "BLOCKED" if "resource preflight" in str(exc) else "FAILED"
        write(output / "failure.json", {"exception": type(exc).__name__, "message": str(exc), "traceback": traceback.format_exc(),
                                        "next_index": completed, "no_retry": True})
    finally:
        write(output / "disposition.json", {"status": status, "planned": len(tasks), "completed": completed,
                                            "remaining": len(tasks)-completed})
        seal(output, status)
    return {"status": status, "completed": completed, "planned": len(tasks)}


def interval(values):
    if len(values) < 2:
        return None
    rng = random.Random(14981)
    samples = sorted(statistics.mean(rng.choices(values, k=len(values))) for _ in range(2000))
    return {"mean": statistics.mean(values), "lower95": samples[49], "upper95": samples[1949], "seed_values": values}


def analyze(source, output):
    archive = json.loads((source / "archive.json").read_text())
    for name, expected in archive["sha256"].items():
        if sha(source / name) != expected:
            raise ValueError("archive mismatch: " + name)
    output.mkdir(parents=True, exist_ok=False)
    entries = [json.loads(line) for line in (source / "index.jsonl").read_text().splitlines()] if (source / "index.jsonl").exists() else []
    groups = defaultdict(list)
    for r in entries:
        groups[(r["domain"], r["cell"]["name"], r["policy"], r["mode"])].append(r)
    cells = [{"domain": key[0], "cell": key[1], "policy": key[2], "mode": key[3], "n_seeds": len(rows),
              "complete_fraction": interval([r["metrics"]["complete_fraction"] for r in rows]),
              "completed_k": sum(r["metrics"]["completed_k"] for r in rows),
              "requested_k": sum(r["metrics"]["requested_k"] for r in rows)} for key, rows in sorted(groups.items())]
    paired = []
    for domain, cell, comparator in itertools.product((TRAFFIC, CLOUD), [c["name"] for c in CELLS], ("mirror_first", "edf", "complete_set")):
        left = {r["seed"]: r for r in groups.get((domain, cell, comparator, "csc"), [])}
        right = {r["seed"]: r for r in groups.get((domain, cell, "fifo", "csc"), [])}
        seeds = sorted(left.keys() & right.keys())
        paired.append({"domain": domain, "cell": cell, "comparator_minus_fifo": comparator,
                       "n_paired_seeds": len(seeds), "complete_fraction_difference": interval([
                           left[s]["metrics"]["complete_fraction"] - right[s]["metrics"]["complete_fraction"] for s in seeds])})
    trajectories = defaultdict(set)
    for r in entries:
        trajectories[(r["domain"], r["seed"])].add(r["summary"]["production_semantic_sha256"])
    summary = {"campaign_status": archive["status"], "completed": len(entries), "cells": cells, "paired": paired,
               "trajectory_mismatch_groups": sum(len(v) != 1 for v in trajectories.values()),
               "unauthorized_mutations_observed": sum(r["summary"]["unauthorized_production_mutations_from_shadow"] for r in entries),
               "replayed_branches": sum(r["replay"]["branches_replayed"] for r in entries),
               "archive_sha256": sha(source / "archive.json"),
               "limits": ["Local J1 and cloud queueing software worlds; no new SUMO or physical cloud measurement.",
                          "Seed intervals descriptive; no statistical equivalence claim.",
                          "EDF differs only when absolute deadlines reorder queued work; ordering verified before collection.",
                          "Changing K/mirror changes the requested evidence; modes are cost ablations."]}
    write(output / "summary.json", summary)
    seal(output, "COMPLETE")
    return {k: summary[k] for k in ("campaign_status", "completed", "trajectory_mismatch_groups", "unauthorized_mutations_observed", "replayed_branches")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("freeze", "collect", "analyze", "run-one"):
        command = sub.add_parser(name)
        command.add_argument("--output", type=Path, required=True)
        if name in ("collect", "run-one"):
            command.add_argument("--frozen", type=Path, required=True)
        if name == "run-one":
            command.add_argument("--index", type=int, required=True)
        if name == "analyze":
            command.add_argument("--source", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "freeze":
        result = freeze(args.output)
    elif args.command == "collect":
        result = collect(args.frozen, args.output)
    elif args.command == "run-one":
        result = run_one(args.frozen, args.output, args.index)
    else:
        result = analyze(args.source, args.output)
    print(json.dumps(result))
