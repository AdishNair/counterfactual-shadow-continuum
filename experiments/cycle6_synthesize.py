"""Deterministic compact synthesis of verified Cycle 6 Gate A analysis."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import statistics


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def summary(values):
    values = [value for value in values if value is not None]
    return {"n": len(values), "median": statistics.median(values) if values else None,
            "min": min(values) if values else None, "max": max(values) if values else None}


def synthesize(source):
    payload = json.loads(Path(source).read_text(encoding="utf-8"))
    runs = payload["runs"]
    complete = [run for run in runs if run.get("status") == "COMPLETE"]
    factorial = [run for run in complete if run["factors"]["kind"] == "factorial"]
    groups = defaultdict(list)
    for run in factorial:
        groups[(run["factors"]["mode"], run["factors"]["condition"])].append(run)
    cells = []
    for (mode, condition), rows in sorted(groups.items()):
        denominator = sum(row["evidence"]["scheduled_measured_epochs"] for row in rows)
        cells.append({"mode": mode, "condition": condition, "runs": len(rows),
            "cadence_p50_ms": summary([r["cadence_ms"]["p50"] for r in rows]),
            "cadence_p95_ms": summary([r["cadence_ms"]["p95"] for r in rows]),
            "cadence_p99_ms": summary([r["cadence_ms"]["p99"] for r in rows]),
            "cadence_max_ms": summary([r["cadence_ms"]["max"] for r in rows]),
            "misses_above_44ms": summary([r["cadence_ms"]["missed_intervals_above_44ms"] for r in rows]),
            "complete_fraction": summary([r["evidence"]["complete_fraction"] for r in rows]),
            "partial_fraction": summary([r["evidence"]["partial_fraction"] for r in rows]),
            "mirror_availability": summary([r["evidence"]["mirror_availability_fraction"] for r in rows]),
            "admitted_fraction": (sum(r["evidence"]["admitted_alternatives"] for r in rows) /
                                  sum(r["evidence"]["requested_alternatives"] for r in rows))
                                  if sum(r["evidence"]["requested_alternatives"] for r in rows) else None,
            "completed_fraction": (sum(r["evidence"]["completed_alternatives"] for r in rows) /
                                   sum(r["evidence"]["requested_alternatives"] for r in rows))
                                   if sum(r["evidence"]["requested_alternatives"] for r in rows) else None,
            "measured_epoch_denominator": denominator,
            "max_physical_inflight_tasks": max(r["resource_high_water_all_epochs"].get("physical_high_water_inflight_tasks", 0) for r in rows),
            "max_physical_inflight_bytes": max(r["resource_high_water_all_epochs"].get("physical_high_water_inflight_bytes", 0) for r in rows),
            "item_rejections": sum(r["resource_high_water_all_epochs"].get("physical_item_rejections", 0) for r in rows),
            "byte_rejections": sum(r["resource_high_water_all_epochs"].get("physical_byte_rejections", 0) for r in rows)})
    storage = []
    for condition in ("control", "preappend", "temporary", "sustained", "torn"):
        rows = [r for r in complete if r["factors"]["kind"] == "storage_fault" and r["factors"]["condition"] == condition]
        dispositions = defaultdict(int)
        for row in rows:
            for key, value in row["evidence"]["persistence_dispositions_all_epochs"]["evidence_dispositions"].items():
                dispositions[key] += value
        storage.append({"condition": condition, "runs": len(rows),
            "production_epochs": [r["production_epochs"] for r in rows],
            "missing_production_epochs": [r["missing_production_epochs"] for r in rows],
            "production_hashes": [r.get("production_semantic_sha256") for r in rows],
            "workload_hashes": [r.get("workload_sha256") for r in rows],
            "complete_fraction": summary([r["evidence"]["complete_fraction"] for r in rows]),
            "persisted_cfr_fraction": summary([r["evidence"]["persisted_cfr_fraction"] for r in rows]),
            "durably_complete_fraction": summary([r["evidence"]["durably_complete_fraction"] for r in rows]),
            "spool_high_water_items": summary([r["resource_high_water_all_epochs"].get("evidence_spool_high_water_items") for r in rows]),
            "spool_high_water_bytes": summary([r["resource_high_water_all_epochs"].get("evidence_spool_high_water_bytes") for r in rows]),
            "persistence_dispositions": dict(dispositions),
            "unauthorized_mutations": sum(r.get("unauthorized_mutations", 0) for r in rows)})
    worst = sorted(factorial, key=lambda row: row["cadence_ms"]["max"], reverse=True)[:10]
    continuous = next(row for row in runs if row["factors"]["kind"] == "continuous")
    return {"schema_version": 1, "completed_runs": len(complete),
            "failed_or_unattempted_runs": len(runs) - len(complete), "factorial_cells": cells,
            "storage_fault_cells": storage,
            "worst_individual_cadence": [{"run_id": r["run_id"], "p95_ms": r["cadence_ms"]["p95"],
                "p99_ms": r["cadence_ms"]["p99"], "max_ms": r["cadence_ms"]["max"],
                "misses_above_44ms": r["cadence_ms"]["missed_intervals_above_44ms"]} for r in worst],
            "global_bounds": {"max_physical_inflight_tasks": max(r["resource_high_water_all_epochs"].get("physical_high_water_inflight_tasks", 0) for r in complete),
                "max_physical_inflight_bytes": max(r["resource_high_water_all_epochs"].get("physical_high_water_inflight_bytes", 0) for r in complete),
                "configured_task_limit_max": max(r["resource_high_water_all_epochs"].get("physical_task_capacity", 0) for r in complete),
                "configured_byte_limit": max(r["resource_high_water_all_epochs"].get("physical_byte_capacity", 0) for r in complete),
                "item_rejections": sum(r["resource_high_water_all_epochs"].get("physical_item_rejections", 0) for r in complete),
                "byte_rejections": sum(r["resource_high_water_all_epochs"].get("physical_byte_rejections", 0) for r in complete),
                "max_spool_items": max(r["resource_high_water_all_epochs"].get("evidence_spool_high_water_items", 0) for r in complete),
                "max_spool_bytes": max(r["resource_high_water_all_epochs"].get("evidence_spool_high_water_bytes", 0) for r in complete)},
            "continuous": continuous,
            "limitations": ["Descriptive synthesis of three paired seeds per factorial cell",
                            "The 10,000-epoch run failed its preregistered host-memory start gate"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = synthesize(args.source)
    Path(args.output).write_bytes(canonical(result))
    print(json.dumps({"completed_runs": result["completed_runs"],
                      "failed_or_unattempted_runs": result["failed_or_unattempted_runs"],
                      "cells": len(result["factorial_cells"])}))
