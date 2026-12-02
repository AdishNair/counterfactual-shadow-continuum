"""Source-frozen, seed-paired SUMO reference evaluation; no policy promotion."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import itertools
import json
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import sys
import time
import traceback

from csc.contracts import ACTIONS, Branch, canonical
from csc.safety import ActuatorGateway, TokenIssuer
from csc.sumo_adapter import (CONTRACT, SCENARIOS, SumoProductionWorld, advance, build_network, capture,
                              demand_file, measured_metrics, predict, restore_simulator, seed_for, start_simulator, warmup)

ROOT = Path(__file__).resolve().parents[1]
MODES = ("production_only", "single_shadow", "mirror", "alternatives_only", "csc_sync", "csc_async")
SOURCES = ("csc/__init__.py", "csc/sumo_adapter.py", "csc/contracts.py", "csc/world.py", "csc/safety.py",
           "experiments/__init__.py", "experiments/sumo_o5.py", "tests/test_sumo_adapter.py",
           "experiments/sumo_o5_analyze.py",
           "research/operational/O5_SUMO_PROTOCOL.md", "research/cycle7/o5/requirements.txt")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with Path(path).open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True, allow_nan=False)


def append(path, value):
    with Path(path).open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(value, sort_keys=True, allow_nan=False) + "\n")


def seal(output, status, failure=None):
    write(output / "manifest.json", {"status": status, "failure": failure, "finished_at": datetime.now(timezone.utc).isoformat(),
          "sha256": {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob("*")) if p.is_file()}})


def environment():
    import sumo
    binary = Path(sumo.SUMO_HOME) / "bin" / "sumo.exe" if os.name == "nt" else Path(sumo.SUMO_HOME) / "bin" / "sumo"
    netconvert = binary.with_name("netconvert.exe" if os.name == "nt" else "netconvert")
    if not binary.is_file() or not netconvert.is_file():
        raise RuntimeError("pinned SUMO binaries not found in package")
    return binary, netconvert, {"python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
            "logical_cpus": os.cpu_count(), "sumo": importlib.metadata.version("eclipse-sumo"),
            "traci": importlib.metadata.version("traci"), "sumolib": importlib.metadata.version("sumolib"),
            "sumo-data": importlib.metadata.version("sumo-data"),
            "binary": str(binary), "binary_sha256": sha(binary), "netconvert_sha256": sha(netconvert),
            "version_output": subprocess.check_output([str(binary), "--version"], text=True, timeout=10)}


def source_snapshot(output):
    hashes = {}
    for name in SOURCES:
        source = ROOT / name
        target = output / "source" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        hashes[name] = sha(source)
    write(output / "source.json", {"sha256": hashes, "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                                  "git_status": subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=ROOT, text=True)})
    return hashes


def choose(anchor, policy):
    state = anchor.hydrate()
    if policy == "fixed":
        return ACTIONS[(state.input_sequence_watermark + 1) // 20 % 2]
    if policy == "queue":
        return "NS_GREEN" if state.queue_ns >= state.queue_ew else "EW_GREEN"
    raise ValueError("unknown production policy")


def execute_mode(connection, command, snapshot, anchor, action, mode, rate, horizon, run_id, log):
    if mode not in MODES:
        raise ValueError("unknown mode")
    restore_simulator(connection, command, snapshot, log)
    for side, limit in anchor.hydrate().policy_context["observed_lane_speed_limits"].items():
        connection.lane.setMaxSpeed(side + "_in_0", limit)
    capability = object()
    world = SumoProductionWorld(connection, capability)
    issuer = TokenIssuer()
    gateway = ActuatorGateway(issuer, world, capability, run_id)
    gateway.open_epoch(0, "production")
    branch = Branch("production", run_id, 0, "PRODUCTION", action, anchor.snapshot_id, 100, 99 + horizon)
    token = issuer.issue(branch, time.time() + 60)
    alternatives = [a for a in ACTIONS if a != action]
    tasks = []
    if mode in ("mirror", "csc_sync", "csc_async"):
        tasks.append((action, "MIRROR"))
    if mode == "single_shadow":
        tasks.append((alternatives[0], "SHADOW"))
    elif mode in ("alternatives_only", "csc_sync", "csc_async"):
        tasks.extend((a, "SHADOW") for a in alternatives)
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(predict, anchor.envelope(), a, role, rate, horizon) for a, role in tasks]
        predictions = None if mode == "csc_async" else [f.result(timeout=5) for f in futures]
        gateway.actuate(token, action)
        commit_ms = (time.perf_counter() - start) * 1000
        trace = world.execute(capability, horizon)
        production_ms = (time.perf_counter() - start) * 1000
        if predictions is None:
            predictions = [f.result(timeout=5) for f in futures]
    return {"run_id": run_id, "mode": mode, "production_action": action, "mirror_count": int(any(r == "MIRROR" for _, r in tasks)),
            "K": sum(r == "SHADOW" for _, r in tasks), "horizon_seconds": horizon, "snapshot_id": anchor.snapshot_id,
            "commit_latency_ms": commit_ms, "production_window_wall_ms": production_ms, "total_wall_ms": (time.perf_counter() - start) * 1000,
            "predictions": predictions, "complete": len(predictions) == len(tasks), "gateway_audit": gateway.audit,
            "production_trace": trace, "production_trace_sha256": hashlib.sha256(canonical(trace)).hexdigest(),
            "production_metrics": measured_metrics(trace), "harness_peak_rss_bytes": peak_rss()}


def peak_rss():
    """Process lifetime high-water, not per-mode simulator memory attribution."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [(name, ctypes.c_size_t) for name in
                       ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                        "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(counters), counters.cb):
            return counters.PeakWorkingSetSize
        return None
    import resource
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == "darwin" else value * 1024


def simulator_block(output, binary, network, seed, scenario, horizons, policies, modes, rate, development=False):
    directory = output / f"{seed}-{scenario}"
    directory.mkdir()
    routes = directory / "demand.rou.xml"
    demand_file(routes, seed, scenario)
    connection = reference = None
    try:
        connection, command = start_simulator(binary, network, routes, seed, directory / "production-sumo.log")
        reference, ref_command = start_simulator(binary, network, routes, seed, directory / "reference-sumo.log")
        history = warmup(connection)
        if scenario == "restriction":
            for c in (connection, reference):
                c.lane.setMaxSpeed("E_in_0", 3.0)
        anchor = capture(connection, history, seed, f"{seed}-{scenario}")
        write(directory / "observations-and-anchor.json", {"history": history, "anchor": anchor.envelope(), "commands": [command, ref_command],
              "traci_version": connection.getVersion(), "scenario": scenario, "seed": seed, "contract": CONTRACT,
              "information_boundary": "routes/saved microstate used only by simulator controller; predictor sees aggregate envelope"})
        snapshot = directory / "decision-state.xml"
        connection.simulation.saveState(str(snapshot))
        for horizon in horizons:
            references = {}
            for action in ACTIONS:
                restore_simulator(reference, ref_command, snapshot, directory / f"reference-{horizon}-{action}.log")
                if scenario == "restriction":
                    reference.lane.setMaxSpeed("E_in_0", 3.0)
                trace = advance(reference, action, "NS_GREEN", horizon)
                references[action] = {"provenance": "offline SUMO alternative trajectory; not physical counterfactual", "trace": trace, "metrics": measured_metrics(trace)}
            write(directory / f"references-{horizon}.json", references)
            for policy in policies:
                action = choose(anchor, policy)
                paired_trace = None
                mode_order = random.Random(f"{seed}:{scenario}:{horizon}:{policy}:mode-order").sample(list(modes), len(modes))
                for mode in mode_order:
                    run_id = f"{seed}-{scenario}-{horizon}-{policy}-{mode}"
                    decision_start = time.perf_counter()
                    assert choose(anchor, policy) == action
                    policy_latency = (time.perf_counter() - decision_start) * 1000
                    row = execute_mode(connection, command, snapshot, anchor, action, mode, rate, horizon, run_id, directory / (run_id + ".log"))
                    row.update(seed=seed, scenario=scenario, policy=policy, semantic_version=CONTRACT, service_rate=rate,
                               policy_decision_latency_ms=policy_latency,
                               started_from_simulator_state_sha256=sha(snapshot), recorded_at=datetime.now(timezone.utc).isoformat())
                    # Dynamics are compared directly, not only via aggregate queues.
                    if row["production_trace"] != references[action]["trace"]:
                        write(directory / (run_id + "-divergence.json"), row)
                        raise RuntimeError("same-action saved-state SUMO reference mismatch")
                    if paired_trace is not None and paired_trace != row["production_trace_sha256"]:
                        raise RuntimeError("execution mode changed production trajectory")
                    paired_trace = row["production_trace_sha256"]
                    if development:
                        row["calibration_candidates"] = {str(r): [predict(anchor.envelope(), a, "MIRROR" if a == action else "SHADOW", r, horizon) for a in ACTIONS] for r in (.5, .8, 1.2)}
                    elif mode == "csc_sync":
                        row["mismatched_predictions"] = [predict(anchor.envelope(), a, "MIRROR" if a == action else "SHADOW", rate * 1.5, horizon) for a in ACTIONS]
                    write(directory / (run_id + ".json"), row)
                    append(output / "index.jsonl", {"path": str((directory / (run_id + ".json")).relative_to(output)), "seed": seed, "scenario": scenario, "horizon": horizon, "policy": policy, "mode": mode, "status": "completed"})
    finally:
        for c in (connection, reference):
            if c is not None:
                c.close()


def collect(output, split, protocol=None):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    status, failure = "failed", None
    try:
        binary, netconvert, env = environment()
        write(output / "environment.json", env)
        hashes = source_snapshot(output)
        if any(env[p] != "1.28.0" for p in ("sumo", "traci", "sumolib", "sumo-data")):
            raise RuntimeError("frozen SUMO/TraCI 1.28.0 required")
        if split == "evaluation":
            frozen = json.loads(Path(protocol).read_text())
            if frozen["sources"] != hashes or frozen["binary_sha256"] != env["binary_sha256"]:
                raise RuntimeError("source/simulator differs from frozen protocol")
            shutil.copyfile(protocol, output / "protocol.json")
            settings = frozen["evaluation"]
            rate = frozen["selected_service_rate"]
        else:
            settings = {"seeds": [seed_for("development", i) for i in range(2 if split == "calibrate" else 1)],
                        "scenarios": ["moderate", "asymmetric"] if split == "calibrate" else ["moderate"],
                        "horizons": [20, 40] if split == "calibrate" else [20], "policies": ["queue"],
                        "modes": ["csc_sync"] if split == "calibrate" else list(MODES)}
            rate = .8
        write(output / "configuration.json", {"split": split, "settings": settings, "service_rate": rate, "contract": CONTRACT})
        network_dir = output / "network"
        network_dir.mkdir()
        build_network(network_dir, netconvert)
        started = time.monotonic()
        for seed, scenario in itertools.product(settings["seeds"], settings["scenarios"]):
            if time.monotonic() - started > 1800:
                raise TimeoutError("campaign 30-minute budget exceeded")
            simulator_block(output, binary, network_dir / "network.net.xml", seed, scenario, settings["horizons"], settings["policies"], settings["modes"], rate, split == "calibrate")
        if split == "calibrate":
            errors = {str(r): [] for r in (.5, .8, 1.2)}
            for entry in records(output):
                row = json.loads((output / entry["path"]).read_text())
                refs = json.loads((output / entry["path"]).parent.joinpath(f"references-{row['horizon_seconds']}.json").read_text())
                for candidate, predictions in row["calibration_candidates"].items():
                    errors[candidate].extend(abs(p["metrics"]["mean_queue"] - refs[p["action"]]["metrics"]["mean_queue"]) for p in predictions)
            scores = {r: statistics.mean(e) for r, e in errors.items()}
            write(output / "calibration.json", {"mean_absolute_queue_errors": scores, "selected_service_rate": float(min(scores, key=lambda r: (scores[r], float(r)))), "selection": "minimum aggregate MAE on development only; lower-rate tie break"})
        status = "passed"
    except Exception:
        failure = traceback.format_exc()
        write(output / "failure.json", {"traceback": failure, "split": split})
        raise
    finally:
        seal(output, status, failure)
    return {"status": status, "output": str(output)}


def records(output):
    return [json.loads(line) for line in (Path(output) / "index.jsonl").read_text().splitlines()]


def verify_archive(output):
    output = Path(output)
    manifest = json.loads((output / "manifest.json").read_text())
    for name, expected in manifest["sha256"].items():
        if sha(output / name) != expected:
            raise RuntimeError("artifact hash mismatch: " + name)
    return manifest


def freeze(calibration, output):
    calibration = Path(calibration)
    if verify_archive(calibration)["status"] != "passed":
        raise RuntimeError("calibration did not complete")
    _, _, env = environment()
    hashes = {f: sha(ROOT / f) for f in SOURCES}
    if json.loads((calibration / "source.json").read_text())["sha256"] != hashes:
        raise RuntimeError("source changed after calibration; retain and diagnose before a new development run")
    evaluation = {"seeds": [seed_for("evaluation", i) for i in range(6)], "scenarios": list(SCENARIOS), "horizons": [20, 40], "policies": ["fixed", "queue"], "modes": list(MODES)}
    assert not set(evaluation["seeds"]) & {seed_for("development", i) for i in range(2)}
    write(output, {"frozen_at": datetime.now(timezone.utc).isoformat(), "sources": hashes, "binary_sha256": env["binary_sha256"],
          "protocol_document_sha256": hashes["research/operational/O5_SUMO_PROTOCOL.md"], "evaluation": evaluation,
          "selected_service_rate": json.loads((calibration / "calibration.json").read_text())["selected_service_rate"],
          "calibration_manifest_sha256": sha(calibration / "manifest.json"), "contract": CONTRACT})
    return {"protocol": str(output), "sha256": sha(output)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("smoke", "calibrate", "evaluate"):
        p = sub.add_parser(command)
        p.add_argument("--output", required=True, type=Path)
        if command == "evaluate":
            p.add_argument("--protocol", required=True, type=Path)
    p = sub.add_parser("freeze")
    p.add_argument("--calibration", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "freeze":
        result = freeze(args.calibration, args.output)
    else:
        result = collect(args.output, "evaluation" if args.command == "evaluate" else args.command, getattr(args, "protocol", None))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
