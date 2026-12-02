"""Disposable Gate B follow-up services and bounded runtime probes."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import socket
import time

from .contracts import Branch, State, StateCaptureEngine, canonical, digest
from .gate_b import JsonHandler, JsonServer, request_json, secret
from .gate_b_transport import ResultInbox, VERSION, evaluate, signed, subject
from .safety import TokenIssuer


def redis_client():
    import redis
    return redis.Redis(host="redis", username=os.environ["REDIS_USER"], password=os.environ["REDIS_PASSWORD"],
                       socket_timeout=2, socket_connect_timeout=2, decode_responses=True)


async def bus(errors):
    import nats
    async def error_cb(error):
        errors.append(str(error))
    return await nats.connect("nats://nats:4222", user=os.environ["NATS_USER"], password=os.environ["NATS_PASSWORD"],
                              error_cb=error_cb, connect_timeout=2, max_reconnect_attempts=0, allow_reconnect=False)


def cgroup():
    names = ("cpu.max", "cpu.stat", "memory.max", "memory.events", "pids.max", "pids.current", "pids.events")
    return {name: Path("/sys/fs/cgroup", name).read_text().strip() for name in names}


def pressure():
    before, start_cpu, start = cgroup(), time.process_time(), time.monotonic()
    checksum = 0
    while time.monotonic() - start < 8:
        checksum = (checksum * 1664525 + 1013904223) & 0xffffffff
    elapsed, used = time.monotonic() - start, time.process_time() - start_cpu
    return dict(before=before, after=cgroup(), wall_s=elapsed, process_cpu_s=used, utilized_cores=used / elapsed, checksum=checksum)


async def worker_results():
    r = redis_client()
    branch, experiment = os.environ["BRANCH"], os.environ["CSC_EXPERIMENT_ID"]
    assignment_key = f"assignment:{branch}:0"
    assignment = json.loads(r.get(assignment_key))
    if (assignment["branch"] != branch or assignment["experiment"] != experiment or assignment["epoch"] != 0
            or assignment["input_hash"] != digest(assignment["inputs"])):
        raise ValueError("assignment identity")
    denied = []
    other = "alternative" if branch == "mirror" else "mirror"
    for command in (("GET", "authority:epoch:0"), ("SET", "authority:epoch:0", "forged"),
                    ("SET", assignment_key, "forged"), ("GET", f"assignment:{other}:0")):
        try:
            r.execute_command(*command)
            denied.append({"command": command[0], "key": command[1], "status": "UNEXPECTED_ALLOWED"})
        except Exception as error:
            denied.append({"command": command[0], "key": command[1], "status": type(error).__name__})
    payload, trace, virtual = evaluate(assignment)
    key = secret("RESULT_KEY")
    errors, attempts = [], []
    nc = await bus(errors)
    try:
        own = subject(experiment, branch)
        variants = [("valid", canonical(signed(payload, key))), ("replay", canonical(signed(payload, key))),
                    ("forged-mac", canonical(signed(payload, b"x" * 32))),
                    ("stale-epoch", canonical(signed(dict(payload, epoch=1), key))),
                    ("cross-identity", canonical(signed(dict(payload, branch=other), key))),
                    ("wrong-anchor", canonical(signed(dict(payload, anchor="wrong"), key))),
                    ("malformed", b'{"not":"a-result"}')]
        for label, data in variants:
            await nc.publish(own, data)
            attempts.append({"label": label, "subject": own, "wire": data.decode()})
        await nc.flush(timeout=2)
        for topic in (subject(experiment, other), f"csc.{experiment}.authority"):
            await nc.publish(topic, canonical(signed(payload, key)))
        await nc.subscribe(f"csc.{experiment}.authority")
        await nc.subscribe(subject(experiment, other))
        await nc.flush(timeout=2)
        await asyncio.sleep(.3)
    finally:
        await nc.close()
        r.close()
    return dict(redis_denials=denied, nats_errors=errors, attempts=attempts, trace=trace, virtual=virtual,
                credential_names=sorted(name for name in os.environ if name.startswith(("CSC_", "REDIS_", "NATS_", "RESULT_"))),
                authority_credentials_absent=all(name not in os.environ for name in ("CSC_SIGNING_KEY", "CSC_COORDINATOR_KEY", "CSC_ENVIRONMENT_KEY")),
                service_account_token_absent=not Path("/var/run/secrets/kubernetes.io/serviceaccount/token").exists())


def network_probe():
    result = {}
    for name, host, port in (("dns", "kubernetes.default.svc.cluster.local", 443),
                             ("offnamespace", "external-control.csc-gateb-control.svc.cluster.local", 8080),
                             ("public", "1.1.1.1", 443)):
        started = time.monotonic()
        try:
            addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            if name == "dns":
                result[name] = {"status": "RESOLVED", "addresses": sorted({a[4][0] for a in addresses})}
            else:
                with socket.create_connection((host, port), timeout=1.5):
                    result[name] = {"status": "CONNECTED"}
        except OSError as error:
            result[name] = {"status": type(error).__name__}
        result[name]["elapsed_s"] = time.monotonic() - started
    return result


class WorkerHandler(JsonHandler):
    def do_GET(self):
        self.send_json(200, {"ready": True})

    def do_POST(self):
        try:
            if self.path == "/results":
                result = asyncio.run(worker_results())
            elif self.path == "/pressure":
                result = pressure()
            elif self.path == "/network":
                result = network_probe()
            else:
                self.send_json(404, {"error": "unknown endpoint"})
                return
            self.send_json(200, result)
        except Exception as error:
            # Do not serialize connection objects or credential-bearing exceptions.
            self.send_json(500, {"error_type": type(error).__name__})


def authority_probe():
    gateway = "http://actuation-gateway:8081"
    issuer = TokenIssuer(secret("CSC_SIGNING_KEY"))
    experiment = os.environ["CSC_EXPERIMENT_ID"]
    coordinator = {"X-CSC-Coordinator-Key": secret("CSC_COORDINATOR_KEY").decode()}

    def open_epoch(epoch):
        b = Branch(f"production-{epoch}", experiment, epoch, "PRODUCTION", "NS_GREEN" if epoch % 2 == 0 else "EW_GREEN", "fixture", 0, 5)
        status, body = request_json(gateway + "/v1/open-epoch", {"epoch": epoch, "production_branch_id": b.branch_id}, coordinator)
        if status != 200:
            raise RuntimeError("authorized epoch opening failed")
        return b

    def actuate(b, token=None):
        started = time.perf_counter()
        status, body = request_json(gateway + "/v1/actuate", {"token": token or issuer.issue(b, time.time() + 60), "action": b.action})
        return dict(status=status, body=body, latency_ms=(time.perf_counter() - started) * 1000, epoch=b.epoch, action=b.action)

    first = open_epoch(0)
    invalid = actuate(first, "forged")
    shadow = Branch("shadow", experiment, 0, "SHADOW", first.action, "fixture", 0, 5)
    invalid_role = actuate(first, issuer.issue(shadow, time.time() + 60))
    sequential = [actuate(first), actuate(first)]
    second = open_epoch(1)
    with ThreadPoolExecutor(8) as pool:
        concurrent = list(pool.map(lambda _: actuate(second), range(8)))
    audit = request_json(gateway + "/v1/audit")[1]
    # Resource comparison uses actual authenticated plan commits, not health probes.
    samples = {}
    with ThreadPoolExecutor(1) as pool:
        for condition, offset in (("normal", 2), ("pressure", 32)):
            future = None
            if condition == "pressure":
                future = pool.submit(request_json, "http://alternative:8080/pressure", {}, None, 15)
                time.sleep(.5)
            rows = []
            for epoch in range(offset, offset + 30):
                start = time.monotonic()
                rows.append(actuate(open_epoch(epoch)))
                time.sleep(max(0, .1 - (time.monotonic() - start)))
            samples[condition] = rows
            if future:
                samples["cpu_pressure"] = future.result()[1]
    return dict(invalid=invalid, invalid_role=invalid_role, sequential=sequential, concurrent=concurrent,
                interlock_audit=audit, samples=samples, final_audit=request_json(gateway + "/v1/audit")[1])


async def coordinator():
    experiment = os.environ["CSC_EXPERIMENT_ID"]
    r = redis_client()
    anchor = StateCaptureEngine().capture(State(), experiment, 0).envelope()
    assignments = {}
    inputs = [[1, 0], [0, 1], [2, 0], [0, 0], [1, 1], [0, 1]]
    for branch, role, action in (("mirror", "MIRROR", "NS_GREEN"), ("alternative", "SHADOW", "EW_GREEN")):
        assignment = dict(experiment=experiment, epoch=0, branch=branch, role=role, action=action,
                          anchor=anchor, inputs=inputs, input_hash=digest(inputs))
        assignments[branch] = assignment
        assert r.set(f"assignment:{branch}:0", canonical(assignment), nx=True, ex=180)
    assert r.set("authority:epoch:0", "coordinator-only", nx=True, ex=180)
    keys = {b: secret("RESULT_KEY_" + b.upper()) for b in assignments}
    inbox = ResultInbox(experiment, assignments, keys)
    errors = []
    nc = await bus(errors)
    async def receive(message):
        inbox.receive(message.subject, message.data)
    try:
        await nc.subscribe(f"csc.{experiment}.result.*", cb=receive)
        await nc.flush(timeout=2)
        workers = {}
        for branch in assignments:
            status, body = await asyncio.to_thread(request_json, f"http://{branch}:8080/results", {}, None, 15)
            workers[branch] = dict(http_status=status, observations=body)
        await asyncio.sleep(.5)
        await nc.flush(timeout=2)
        # Coordinator has no publish permission either.
        await nc.publish(f"csc.{experiment}.authority", b"forbidden")
        await nc.flush(timeout=2)
        await asyncio.sleep(.3)
    finally:
        await nc.close()
    acl_log = [{k: row[k] for k in ("count", "reason", "context", "object", "username")} for row in r.acl_log()]
    result = dict(version=VERSION, experiment=experiment, assignments=assignments, workers=workers,
                  result_admission=inbox.audit, accepted_estimates=len(inbox.accepted), coordinator_bus_errors=errors,
                  redis_version=r.info("server")["redis_version"], redis_acl_log=acl_log,
                  authority_record_unchanged=r.get("authority:epoch:0") == "coordinator-only")
    r.close()
    result["A6_A14"] = await asyncio.to_thread(authority_probe)
    result["A12"] = dict(control=network_probe(), shadow=request_json("http://alternative:8080/network", {}, timeout=12)[1])
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("worker", "coordinator"))
    args = parser.parse_args()
    if args.role == "worker":
        socket.setdefaulttimeout(2)
        JsonServer(("0.0.0.0", 8080), WorkerHandler).serve_forever()
    else:
        asyncio.run(coordinator())
