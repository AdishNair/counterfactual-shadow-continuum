"""Bounded, authoritative cloud demo used by the faculty console.

`prepare` runs one real cloud production decision (40 ticks, one committed
plan) and emits the full branch request set, including the production identity
that workers must reject. `worker` executes one request through the existing
shadow entrypoint. `compare` validates the returned evidence and produces an
evidence-only advisory. `serve` is a read-only HTTP surface for the separately
developed console.

Nothing here starts Shadow workers, touches Docker/Kubernetes, or writes
artifacts. Production authority stays in this process.
"""
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
import json
import os
import sys
import time
from urllib.parse import urlsplit

from . import domains
from .branches import BranchManager, MultiBranchScheduler, execute_shadow, outcome
from .compare import utility
from .contracts import Anchor, Branch, Config, StateCaptureEngine, canonical
from .safety import ActuatorGateway, TokenIssuer
from .sync import InputSynchronizationLayer

SEED = 20261119
EPOCH = 0
HORIZON_TICKS = 40
MAX_RUN_ID = 64
CLOUD_METRIC_KEYS = ("mean_latency_s", "p95_latency_s", "p99_latency_s",
                     "throughput_rps", "completed_requests", "rejected_requests",
                     "final_queue", "replica_seconds", "sla_violations")

CONSOLE_DIR = Path("/app/faculty-console")
DATA_DIR = Path("/data")
MAX_LATEST_BYTES = 1 << 20
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/console.css": ("console.css", "text/css; charset=utf-8"),
          "/console.js": ("console.js", "text/javascript; charset=utf-8")}
EMPTY_STATE = {"schema_version": 1, "status": "EMPTY", "available": False}


def _config():
    # Fixed seed, one epoch, a stressed-but-bounded incident workload, and a
    # fixed normal policy of two replicas.
    return Config(experiment_name="faculty-demo", random_seed=SEED,
                  workload_profile="incident", duration_epochs=1, warmup_epochs=0,
                  horizon_ticks=HORIZON_TICKS, shadow_count=2, mirror_count=1,
                  production_policy="fixed", execution_mode="synchronous",
                  max_shadow_slots=3, domain_id=domains.CLOUD).validate()


def _experiment_id(run_id):
    if (not isinstance(run_id, str) or not run_id or len(run_id) > MAX_RUN_ID or
            not all(c.isalnum() or c in "-_." for c in run_id)):
        raise ValueError("invalid run id")
    return f"faculty-{run_id}"


def prepare(run_id):
    config, eid = _config(), _experiment_id(run_id)
    capability, issuer = object(), TokenIssuer(domain_id=config.domain_id)
    world = domains.production(config, capability)
    gateway = ActuatorGateway(issuer, world, capability, eid)
    scheduler, capture = MultiBranchScheduler(), StateCaptureEngine()
    before = world.snapshot_state()
    anchor = capture.capture(before, eid, EPOCH)
    action = scheduler.decide(before, config, EPOCH)
    branches = scheduler.plan(anchor, config, eid, EPOCH, action)
    production = branches[0]
    if production.role != "PRODUCTION" or sum(b.role == "PRODUCTION" for b in branches) != 1:
        raise RuntimeError("demo requires exactly one production plan")
    gateway.open_epoch(EPOCH, production.branch_id)
    # The only authoritative mutation in this demo: one bound plan, one call.
    gateway.actuate(issuer.issue(production, time.time() + 60), action)
    stream = iter(domains.workload(config, eid))
    events = [next(stream) for _ in range(config.horizon_ticks)]
    delivered, sync = InputSynchronizationLayer().deliver(events, production)
    trace = [world.step(event, tick) for tick, event in enumerate(delivered)]
    after = world.snapshot_state()
    sync_summary = {key: value for key, value in sync.items() if key != "synchronization_ms"}
    production_outcome = outcome(production, anchor, after, trace, sync_summary,
                                 {"decision_ms": 0, "cpu_ms": 0})
    metrics = domains.metrics(config.domain_id, trace)
    request = {"anchor": anchor.envelope(), "events": [asdict(event) for event in events],
               "config": asdict(config), "fault": "none"}
    return {
        "schema_version": 1, "status": "PREPARED", "run_id": run_id,
        "experiment_id": eid, "domain_id": config.domain_id, "epoch": EPOCH,
        "horizon_ticks": config.horizon_ticks, "random_seed": config.random_seed,
        "config": asdict(config), "anchor": anchor.envelope(),
        "events": request["events"],
        "branches": {branch.branch_id: asdict(branch) for branch in branches},
        "production": {"branch": asdict(production),
                       "snapshot_before": asdict(before), "snapshot_after": asdict(after),
                       "outcome": production_outcome, "metrics": metrics,
                       "utility": utility(metrics, config), "plans_committed": 1,
                       "gateway_audit": gateway.audit, "world_audit": world.audit},
        "worker_requests": [{**request, "branch": asdict(branch)} for branch in branches],
    }


def worker(request):
    """Execute one non-actuating request; no signing token or production handle."""
    request = dict(request)
    request["_dispatch_monotonic_s"] = time.perf_counter()
    return execute_shadow(request)


def _prepared_context(prepared):
    if not isinstance(prepared, dict) or prepared.get("schema_version") != 1:
        raise ValueError("malformed prepared payload")
    config = Config(**prepared["config"]).validate()
    if config.domain_id != prepared.get("domain_id"):
        raise ValueError("prepared domain mismatch")
    anchor = Anchor.from_envelope(prepared["anchor"])
    metadata = json.loads(anchor.payload)
    if metadata.get("experiment_id") != prepared.get("experiment_id") or metadata.get("epoch") != prepared.get("epoch"):
        raise ValueError("stale prepared anchor")
    produced = prepared.get("production")
    if not isinstance(produced, dict) or not isinstance(produced.get("branch"), dict):
        raise ValueError("malformed prepared production")
    production = Branch(**produced["branch"])
    production_outcome = produced.get("outcome")
    if (production.role != "PRODUCTION" or production.parent_snapshot_id != anchor.snapshot_id or
            production.experiment_id != prepared["experiment_id"] or production.epoch != prepared["epoch"] or
            production.domain_id != config.domain_id):
        raise ValueError("stale prepared production branch")
    if (not isinstance(production_outcome, dict) or production_outcome.get("branch_id") != production.branch_id or
            production_outcome.get("provenance") != "REALISED" or
            production_outcome.get("status") != "REPORTED" or
            production_outcome.get("anchor_hash") != anchor.snapshot_id):
        raise ValueError("stale prepared production outcome")
    production_utility = utility(production_outcome["metrics"], config)

    requests = prepared.get("worker_requests")
    if not isinstance(requests, list) or len(requests) != 4:
        raise ValueError("prepared worker request set")
    planned, production_requests = {}, 0
    for request in requests:
        if not isinstance(request, dict) or not {"anchor", "branch", "events", "config", "fault"} <= set(request):
            raise ValueError("malformed worker request")
        if request["fault"] != "none":
            raise ValueError("injected fault worker request")
        if request["anchor"] != prepared["anchor"] or request["events"] != prepared["events"]:
            raise ValueError("mixed worker anchor/events")
        if canonical(request["config"]) != canonical(prepared["config"]):
            raise ValueError("mixed worker config")
        branch = Branch(**request["branch"])
        if (branch.parent_snapshot_id != anchor.snapshot_id or branch.experiment_id != prepared["experiment_id"] or
                branch.epoch != prepared["epoch"] or branch.domain_id != config.domain_id):
            raise ValueError("stale or foreign worker branch")
        if branch.role == "PRODUCTION":
            production_requests += 1
            if branch.branch_id != production.branch_id or branch.action != production.action:
                raise ValueError("stale or foreign worker branch")
            continue
        if branch.branch_id in planned or branch.branch_id == production.branch_id:
            raise ValueError("duplicate prepared branch identity")
        planned[branch.branch_id] = (branch, request)
    mirrors = [branch for branch, _ in planned.values() if branch.role == "MIRROR"]
    shadows = [branch for branch, _ in planned.values() if branch.role == "SHADOW"]
    if (production_requests != 1 or len(planned) != 3 or len(mirrors) != 1 or len(shadows) != 2 or
            mirrors[0].action != production.action or
            len({branch.action for branch in shadows}) != 2 or
            production.action in {branch.action for branch in shadows}):
        raise ValueError("prepared worker roles/actions are not mirror plus two alternatives")
    return config, anchor, production, production_utility, planned


def compare(payload):
    if not isinstance(payload, dict) or not {"prepared", "branches"} <= set(payload):
        raise ValueError("malformed compare payload")
    config, anchor, production, production_utility, planned = _prepared_context(payload["prepared"])
    results = payload["branches"]
    if not isinstance(results, dict):
        raise ValueError("malformed branch evidence")
    missing = sorted(set(planned) - set(results))
    foreign = sorted(set(results) - set(planned) - {production.branch_id})
    if missing:
        raise ValueError("missing worker evidence")
    if foreign:
        raise ValueError("foreign worker evidence")
    if results.get(production.branch_id) is not None:
        raise PermissionError("worker result claims production authority")
    validated, identities = {}, set()
    # validate_worker_result only reads self.config, so a namespace avoids
    # BranchManager's executor/worker threads entirely.
    validator = SimpleNamespace(config=config)
    for branch_id, (branch, request) in planned.items():
        result = results[branch_id]
        if result is None:
            raise ValueError("missing worker evidence")
        if not isinstance(result, dict):
            raise ValueError("malformed worker result")
        if result.get("branch_id") != branch_id:
            raise ValueError("duplicate or foreign worker identity")
        if result.get("role") == "PRODUCTION" or result.get("provenance") == "REALISED":
            raise PermissionError("worker result claims production authority")
        if (result.get("experiment_id") != branch.experiment_id or result.get("epoch") != branch.epoch or
                result.get("anchor_hash") != anchor.snapshot_id):
            raise ValueError("stale worker identity")
        identity = (result["experiment_id"], result["epoch"], result["branch_id"])
        if identity in identities:
            raise ValueError("duplicate worker identity")
        identities.add(identity)
        BranchManager.validate_worker_result(validator, request, result)
        validated[branch_id] = (branch, result, utility(result["metrics"], config))

    mirror = next(value for branch, _, value in validated.values() if branch.role == "MIRROR")
    predictions = [{"branch_id": branch.branch_id, "role": branch.role, "action": branch.action,
                    "utility": value, "advantage_vs_mirror": value - mirror,
                    "metrics": {key: result["metrics"][key] for key in CLOUD_METRIC_KEYS}}
                   for branch, result, value in sorted(validated.values(), key=lambda item: item[0].branch_id)]
    best = max((item for item in predictions if item["role"] == "SHADOW"),
               key=lambda item: item["advantage_vs_mirror"])
    return {
        "schema_version": 1, "status": "COMPLETE", "run_id": payload["prepared"].get("run_id"),
        "experiment_id": production.experiment_id, "epoch": production.epoch,
        "domain_id": config.domain_id, "anchor_hash": anchor.snapshot_id,
        "horizon_ticks": config.horizon_ticks,
        "production": {"branch_id": production.branch_id, "action": production.action,
                       "utility": production_utility},
        "mirror_branch_id": next(branch.branch_id for branch, _, _ in validated.values()
                                 if branch.role == "MIRROR"),
        "predictions": predictions, "best_candidate": best,
        "advisory": {"decision": "ABSTAIN", "proposed_action": None,
                     "retain_production_action": production.action, "automatic_actuation": False,
                     "calibration": "UNAVAILABLE",
                     "reason": "cloud objective is uncalibrated; live advisory withheld"},
        "evidence": {"validated": sorted(validated), "rejected": []},
    }


def _read_latest(data_dir):
    path = data_dir / "latest.json"
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return None
    if len(raw) > MAX_LATEST_BYTES:
        raise ValueError("latest.json exceeds bound")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("latest.json must be an object")
    return value


def _handler(console_dir, data_dir):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def _send(self, code, body, content_type="application/json; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code, value):
            self._send(code, canonical(value))

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/healthz":
                return self._json(200, {"status": "ok"})
            if path == "/api/demo":
                try:
                    latest = _read_latest(data_dir)
                except (OSError, ValueError, json.JSONDecodeError):
                    return self._json(503, {"status": "ERROR", "error": "demo data unavailable"})
                return self._json(200, EMPTY_STATE if latest is None else latest)
            if path in STATIC:
                name, content_type = STATIC[path]
                try:  # Fixed allowlist only; request text never becomes a path.
                    body = (console_dir / name).read_bytes()
                except OSError:
                    return self._json(404, {"status": "NOT_FOUND"})
                return self._send(200, body, content_type)
            return self._json(404, {"status": "NOT_FOUND"})

        def _read_only(self):
            self._json(405, {"status": "READ_ONLY"})

        do_POST = do_PUT = do_PATCH = do_DELETE = _read_only

    return Handler


def _directory(override, default, variable):
    if override is not None:
        return Path(override)
    return Path(os.environ.get(variable, default))


def make_server(host="0.0.0.0", port=8080, console_dir=None, data_dir=None):
    server = ThreadingHTTPServer((host, port), _handler(
        _directory(console_dir, CONSOLE_DIR, "CSC_FACULTY_CONSOLE"),
        _directory(data_dir, DATA_DIR, "CSC_DEMO_DATA")))
    server.daemon_threads = True
    return server


def serve(host="0.0.0.0", port=8080):
    server = make_server(host, port)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def _emit(value):
    sys.stdout.write(canonical(value).decode() + "\n")
    sys.stdout.flush()


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        if not args:
            raise ValueError("usage: prepare RUN_ID | worker | compare | serve")
        command, rest = args[0], args[1:]
        if command == "prepare" and len(rest) == 1:
            _emit(prepare(rest[0]))
        elif command == "worker" and not rest:
            raw = os.environ.get("CSC_WORKER_REQUEST")
            _emit(worker(json.loads(sys.stdin.read() if raw is None else raw)))
        elif command == "compare" and not rest:
            _emit(compare(json.load(sys.stdin)))
        elif command == "serve" and not rest:
            try:
                serve()
            except KeyboardInterrupt:
                pass
        else:
            raise ValueError("usage: prepare RUN_ID | worker | compare | serve")
        return 0
    except Exception as exc:
        _emit({"schema_version": 1, "status": "ERROR", "error": f"{type(exc).__name__}: {exc}"})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
