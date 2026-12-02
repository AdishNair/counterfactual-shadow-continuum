"""Read-only O5 publication audit; reconstruct metrics without launching SUMO."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import itertools
import json
from pathlib import Path
import random
import statistics
import sys


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def queue(trace):
    return statistics.mean(r["queue_ns"] + r["queue_ew"] for r in trace)


def audit_o4(root, output):
    root = Path(root)
    attempt = root / "attempt-02"
    summary = read(attempt / "summary.json")
    assert summary["status"] == summary["cleanup"] == "passed"
    for name, expected in summary["artifact_sha256"].items():
        assert sha(attempt / name) == expected
    pods = read(attempt / "pods.json")["items"]
    assert len(pods) == 9
    image = "csc-cloud-pilot@sha256:89e730490850154832e4879f0b482f73f591fdf46fddb9d006b8a01944d35d1b"
    assert all(p["status"]["containerStatuses"][0]["imageID"] == "docker.io/library/" + image for p in pods)
    rows = [json.loads(s) for s in (attempt / "coordinator.jsonl").read_text().splitlines()]
    requests = [r for r in rows if r.get("kind") == "request"]
    assert len(requests) == 120 and all(r["success"] and r["http_status"] == 200 for r in requests)
    probes = [json.loads(s) for s in read(root / "attempt-02-observations/observer-isolation-security.json")["stdout"].splitlines()]
    assert probes[1]["status"] == 200 and probes[2]["error"] == "TimeoutError"
    cleanup = read(root / "final-cleanup-check.json")
    assert cleanup["returncode"] == 0 and not cleanup["stdout"].strip()
    result = {"status": "passed", "pods": len(pods), "successful_requests": len(requests), "image": image,
              "allowed_control": "30 successful coordinator-to-production requests", "prohibited_observation": "mirror-to-production health timeout, with healthy local and production controls",
              "cleanup": "pilot namespace absent", "scope": "bounded single-host controlled deployment; no universal containment claim",
              "summary_sha256": sha(attempt / "summary.json")}
    with Path(output).open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    return result


def audit(raw, regenerated, output):
    raw, regenerated = Path(raw).resolve(), Path(regenerated).resolve()
    frozen = read(raw / "protocol.json")
    for name, digest in read(raw / "manifest.json")["sha256"].items():
        assert sha(raw / name) == digest, name
    assert frozen["sources"] == read(raw / "source.json")["sha256"]
    for name, digest in frozen["sources"].items():
        assert sha(raw / "source" / name) == digest, name
    # Import only the archived model, with bytecode writes disabled.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(raw / "source"))
    from csc.sumo_adapter import predict, seed_for
    registry = frozen["evaluation"]
    entries = [json.loads(s) for s in (raw / "index.jsonl").read_text().splitlines()]
    fields = ("seed", "scenario", "horizon", "policy", "mode")
    expected = set(itertools.product(*(registry[k] for k in ("seeds", "scenarios", "horizons", "policies", "modes"))))
    keys = [tuple(e[k] for k in fields) for e in entries]
    assert len(keys) == len(set(keys)) and set(keys) == expected
    assert set(registry["seeds"]).isdisjoint(seed_for("development", i) for i in range(3))
    errors = defaultdict(list)
    paired_hashes, unique_agreement = {}, {}
    agreement, timestamps, predictions = 0, [], 0
    block_cache = {}
    for entry in entries:
        path = raw / entry["path"]
        row = read(path)
        for field in ("seed", "scenario", "policy", "mode"):
            assert row[field] == entry[field]
        h, action = row["horizon_seconds"], row["production_action"]
        assert h == entry["horizon"] and row["complete"]
        if path.parent not in block_cache:
            observed = read(path.parent / "observations-and-anchor.json")
            anchor = observed["anchor"]
            assert hashlib.sha256(anchor["payload"].encode()).hexdigest() == anchor["snapshot_id"]
            state = json.loads(anchor["payload"])["state"]
            history = observed["history"]
            assert len(history) == 100 and history[-1]["simulation_time"] == 100
            counts = Counter("NS" if v[0] in "NS" else "EW" for r in history[-20:] for v in r["inserted"])
            assert state["recent_arrivals"] == [counts["NS"] / 20, counts["EW"] / 20]
            assert state["queue_ns"] == history[-1]["queue_ns"] and state["queue_ew"] == history[-1]["queue_ew"]
            assert state["input_sequence_watermark"] == 99 and state["policy_context"]["observed_at"] == 100
            block_cache[path.parent] = (anchor, state)
        anchor, state = block_cache[path.parent]
        assert row["snapshot_id"] == anchor["snapshot_id"]
        assert row["started_from_simulator_state_sha256"] == sha(path.parent / "decision-state.xml")
        expected_action = ("NS_GREEN" if state["queue_ns"] >= state["queue_ew"] else "EW_GREEN") if row["policy"] == "queue" else "EW_GREEN"
        assert action == expected_action
        references = read(path.parent / f"references-{h}.json")
        for a, reference in references.items():
            trace = reference["trace"]
            assert len(trace) == h and abs(queue(trace) - reference["metrics"]["mean_queue"]) < 1e-12
            for tick, r in enumerate(trace):
                assert r["simulation_time"] == 101 + tick
                colour, phase = "green", "NS_GREEN"
                switch = 0 if a == "EW_GREEN" else (h // 2 if a == "BALANCED" else h)
                if tick >= switch:
                    colour = "yellow" if tick < switch + 3 else "all_red" if tick == switch + 3 else "green"
                    phase = "NS_GREEN" if tick < switch + 4 else "EW_GREEN"
                assert (r["colour"], r["phase"]) == (colour, phase)
                assert len(r["signal"]) == 4 and not (r["signal"].count("G") > 2)
        assert row["production_trace"] == references[action]["trace"]
        assert abs(queue(row["production_trace"]) - row["production_metrics"]["mean_queue"]) < 1e-12
        digest = hashlib.sha256(json.dumps(row["production_trace"], sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        assert digest == row["production_trace_sha256"]
        key = tuple(entry[k] for k in fields[:-1])
        assert paired_hashes.setdefault(key, digest) == digest
        for p in row["predictions"] + row.get("mismatched_predictions", []):
            rerun = predict(anchor, p["action"], p["role"], p["service_rate"], h)
            assert json.dumps(rerun, sort_keys=True) == json.dumps(p, sort_keys=True)
            assert all(v["result"] == "VIRTUAL_ONLY" for v in p["virtual_actuation"])
        predictions += len(row["predictions"])
        timestamps.append(datetime.fromisoformat(row["recorded_at"]))
        if row["mode"] != "csc_sync":
            continue
        initial = state["queue_ns"] + state["queue_ew"]
        alternative = [p for p in row["predictions"] if p["action"] != action]
        fluid = statistics.mean(abs(queue(p["trace"]) - queue(references[p["action"]]["trace"])) for p in alternative)
        persistence = statistics.mean(abs(initial - queue(references[p["action"]]["trace"])) for p in alternative)
        errors[row["seed"]].append((fluid, persistence))
        best = min(row["predictions"], key=lambda p: (queue(p["trace"]), ("NS_GREEN", "EW_GREEN", "BALANCED").index(p["action"])))
        optimal = min(queue(r["trace"]) for r in references.values())
        agrees = queue(references[best["action"]]["trace"]) - optimal <= 1e-9
        agreement += agrees
        unique_agreement[row["seed"], row["scenario"], h] = agrees
    fluid = [statistics.mean(a for a, b in errors[s]) for s in sorted(errors)]
    persistence = [statistics.mean(b for a, b in errors[s]) for s in sorted(errors)]
    differences = [statistics.mean(b - a for a, b in errors[s]) for s in sorted(errors)]
    rng = random.Random(91917)
    bootstrap = sorted(statistics.mean(rng.choices(differences, k=len(differences))) for _ in range(2000))
    rebuilt = read(regenerated / "summary.json")
    assert abs(statistics.mean(fluid) - rebuilt["estimates"]["fluid"]["alternative_mae"]["mean"]) < 1e-12
    assert abs(statistics.mean(persistence) - rebuilt["estimates"]["persistence"]["alternative_mae"]["mean"]) < 1e-12
    assert abs(bootstrap[49] - rebuilt["paired_persistence_minus_fluid_mae"]["lower95"]) < 1e-12
    assert min(timestamps) > datetime.fromisoformat(frozen["frozen_at"])
    result = {"status": "passed", "raw_manifest_sha256": sha(raw / "manifest.json"), "factorial_records": len(entries),
              "paired_policy_windows": len(paired_hashes), "seed_clusters": len(errors), "requested_predictions": predictions,
              "fluid_mae": statistics.mean(fluid), "persistence_mae": statistics.mean(persistence),
              "absolute_reduction": statistics.mean(differences), "relative_reduction_percent": 100 * statistics.mean(differences) / statistics.mean(persistence),
              "paired_reduction_interval": [bootstrap[49], bootstrap[1949]], "policy_indexed_action_agreement": [agreement, sum(len(v) for v in errors.values())],
              "distinct_action_set_agreement": [sum(unique_agreement.values()), len(unique_agreement)],
              "assumptions": ["Six seed clusters share one network, simulator and host; not six independent operational environments.",
                              "Ranking/regret duplicate identical three-action sets across two production-policy labels; 56/72 distinct sets equals 112/144 policy-indexed sets.",
                              "Paired persistence sees the same anchor but ignores arrival forecasts and development calibration; no architecture-induced accuracy gain established.",
                              "SUMO dynamics are independent of the fluid predictor, but production/reference share the adapter, demand and queue metric.",
                              "Bootstrap is conditional/descriptive with six clusters, not a generalization or trust certificate."]}
    with Path(output).open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, type=Path)
    parser.add_argument("--regenerated", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.raw, args.regenerated, args.output), indent=2))
