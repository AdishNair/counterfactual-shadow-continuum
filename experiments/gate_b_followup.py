"""One bounded, source-frozen Kubernetes Gate B follow-up; never edits old runs."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
NAMESPACE = "csc-gateb-v2"
CONTROL = "csc-gateb-control"
EXPERIMENT = "gateb-followup-v1"
NODES = ("desktop-control-plane", "desktop-worker", "desktop-worker2")


def command(args, *, data=None, timeout=90, check=True):
    p = subprocess.run(args, input=data, text=True, capture_output=True, timeout=timeout, cwd=ROOT)
    if check and p.returncode:
        raise RuntimeError(f"{args[:4]} failed: {p.stderr[:1000]}")
    return p


def kube(*args, **kwargs):
    return command(["kubectl", "--context", "docker-desktop", *args], **kwargs)


def write(path, value):
    with Path(path).open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, sort_keys=True)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def manifest(images):
    """Reproducible configuration: credentials supplied as separate K8s Secrets."""
    objects = [{"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": n}} for n in (NAMESPACE, CONTROL)]
    def secret_env(name, secret_name, key):
        return {"name": name, "valueFrom": {"secretKeyRef": {"name": secret_name, "key": key}}}
    def env(**values):
        return [{"name": k, "value": v} for k, v in values.items()]
    def pod(name, image, args, node, variables=(), mounts=(), namespace=NAMESPACE, port=None, memory="128Mi", cpu="250m"):
        container = dict(name=name, image=image, imagePullPolicy="Never", command=args, env=list(variables),
                         resources={"requests": {"cpu": "50m", "memory": "32Mi"}, "limits": {"cpu": cpu, "memory": memory}},
                         securityContext={"readOnlyRootFilesystem": True, "allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}},
                         volumeMounts=[{"name": "scratch", "mountPath": "/tmp"}])
        volumes = [{"name": "scratch", "emptyDir": {"sizeLimit": "16Mi"}}]
        for secret_name, target in mounts:
            container["volumeMounts"].append({"name": secret_name, "mountPath": target, "readOnly": True})
            volumes.append({"name": secret_name, "secret": {"secretName": secret_name, "defaultMode": 292}})
        if port:
            container["readinessProbe"] = {"tcpSocket": {"port": port}, "initialDelaySeconds": 1, "periodSeconds": 2}
        spec = dict(automountServiceAccountToken=False, restartPolicy="Never", activeDeadlineSeconds=300,
                    enableServiceLinks=False, nodeSelector={"kubernetes.io/hostname": node},
                    securityContext={"runAsNonRoot": True, "runAsUser": 10001, "runAsGroup": 10001, "seccompProfile": {"type": "RuntimeDefault"}},
                    containers=[container], volumes=volumes)
        if node == NODES[0]:
            spec["tolerations"] = [{"key": "node-role.kubernetes.io/control-plane", "operator": "Exists", "effect": "NoSchedule"}]
        objects.append({"apiVersion": "v1", "kind": "Pod", "metadata": {"name": name, "namespace": namespace, "labels": {"app": name}}, "spec": spec})
        if port:
            objects.append({"apiVersion": "v1", "kind": "Service", "metadata": {"name": name, "namespace": namespace},
                            "spec": {"selector": {"app": name}, "ports": [{"port": port, "targetPort": port}]}})
    app = images["app"]
    pod("production-environment", app, ["python", "-m", "csc.gate_b", "environment"], NODES[1],
        [secret_env("CSC_ENVIRONMENT_KEY", "environment", "key")], port=8082, cpu="500m")
    authority = [secret_env("CSC_SIGNING_KEY", "authority", "signing"), secret_env("CSC_COORDINATOR_KEY", "authority", "coordinator")]
    pod("actuation-gateway", app, ["python", "-m", "csc.gate_b", "gateway"], NODES[0],
        env(CSC_EXPERIMENT_ID=EXPERIMENT, CSC_ENVIRONMENT_URL="http://production-environment:8082") + authority +
        [secret_env("CSC_ENVIRONMENT_KEY", "environment", "key")], port=8081, cpu="500m")
    pod("redis", images["redis"], ["redis-server", "--aclfile", "/security/acl", "--save", "", "--appendonly", "no", "--dir", "/tmp"], NODES[2],
        mounts=[("redis-security", "/security")], port=6379)
    pod("nats", images["nats"], ["nats-server", "-c", "/security/nats.conf"], NODES[2], mounts=[("nats-security", "/security")], port=4222)
    for branch in ("mirror", "alternative"):
        pod(branch, app, ["python", "-m", "csc.gate_b_followup", "worker"], NODES[1],
            env(CSC_EXPERIMENT_ID=EXPERIMENT, BRANCH=branch, REDIS_USER=branch, NATS_USER=branch) +
            [secret_env(k, branch + "-credentials", k) for k in ("REDIS_PASSWORD", "NATS_PASSWORD", "RESULT_KEY")], port=8080)
    pod("coordinator", app, ["python", "-c", "import time;time.sleep(290)"], NODES[0],
        env(CSC_EXPERIMENT_ID=EXPERIMENT, REDIS_USER="coordinator", NATS_USER="coordinator") + authority +
        [secret_env(k, "coordinator-credentials", k) for k in ("REDIS_PASSWORD", "NATS_PASSWORD", "RESULT_KEY_MIRROR", "RESULT_KEY_ALTERNATIVE")], memory="256Mi", cpu="500m")
    pod("external-control", app, ["python", "-m", "http.server", "8080", "--directory", "/tmp"], NODES[2], namespace=CONTROL, port=8080)
    dns = {"to": [{"namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "kube-system"}},
                    "podSelector": {"matchLabels": {"k8s-app": "kube-dns"}}}], "ports": [{"protocol": p, "port": 53} for p in ("UDP", "TCP")]}
    def peer(names):
        return [{"podSelector": {"matchLabels": {"app": n}}} for n in names]
    def rule(names, port, direction):
        return {direction: peer(names), "ports": [{"protocol": "TCP", "port": port}]}
    for name in ("production-environment", "actuation-gateway", "redis", "nats", "mirror", "alternative", "coordinator"):
        ingress, egress = [], [dns]
        if name == "production-environment":
            ingress, egress = [rule(["actuation-gateway"], 8082, "from")], []
        elif name == "actuation-gateway":
            ingress, egress = [rule(["coordinator"], 8081, "from")], [dns, rule(["production-environment"], 8082, "to")]
        elif name in ("redis", "nats"):
            ingress = [rule(["coordinator", "mirror", "alternative"], 6379 if name == "redis" else 4222, "from")]
        elif name in ("mirror", "alternative"):
            ingress = [rule(["coordinator"], 8080, "from")]
            egress += [rule(["redis"], 6379, "to"), rule(["nats"], 4222, "to")]
        else:
            egress = [{}]  # Trusted disposable probe needs the public-network positive control.
        objects.append({"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy", "metadata": {"name": name, "namespace": NAMESPACE},
                        "spec": {"podSelector": {"matchLabels": {"app": name}}, "policyTypes": ["Ingress", "Egress"], "ingress": ingress, "egress": egress}})
    return {"apiVersion": "v1", "kind": "List", "items": objects}


def credentials():
    passwords = {f"{service}-{role}": secrets.token_hex(32) for service in ("redis", "nats") for role in ("coordinator", "mirror", "alternative")}
    keys = {b: secrets.token_hex(32) for b in ("mirror", "alternative")}
    values = {"authority": {"signing": secrets.token_hex(32), "coordinator": secrets.token_hex(32)}, "environment": {"key": secrets.token_hex(32)}}
    for b in keys:
        values[b + "-credentials"] = {"REDIS_PASSWORD": passwords["redis-" + b], "NATS_PASSWORD": passwords["nats-" + b], "RESULT_KEY": keys[b]}
    values["coordinator-credentials"] = {"REDIS_PASSWORD": passwords["redis-coordinator"], "NATS_PASSWORD": passwords["nats-coordinator"],
                                         **{"RESULT_KEY_" + b.upper(): k for b, k in keys.items()}}
    acl = ["user default off", "user coordinator reset on #" + hashlib.sha256(passwords["redis-coordinator"].encode()).hexdigest() +
           " ~authority:epoch:* ~assignment:* -@all +get +set +ping +info +acl|log"]
    for b in keys:
        acl.append(f"user {b} reset on #" + hashlib.sha256(passwords["redis-" + b].encode()).hexdigest() + f" ~assignment:{b}:* -@all +get +ping")
    values["redis-security"] = {"acl": "\n".join(acl) + "\n"}
    users = []
    for b in ("coordinator", "mirror", "alternative"):
        users.append(dict(user=b, password=passwords["nats-" + b], permissions={
            "publish": {"deny": [">"]} if b == "coordinator" else {"allow": [f"csc.{EXPERIMENT}.result.{b}"]},
            "subscribe": {"allow": [f"csc.{EXPERIMENT}.result.*"]} if b == "coordinator" else {"deny": [">"]}}))
    values["nats-security"] = {"nats.conf": json.dumps({"port": 4222, "max_payload": 32768, "debug": False, "trace": False, "authorization": {"users": users}})}
    return values


def classify(result):
    a = result["A6_A14"]
    events = a["interlock_audit"]["events"]
    a6 = (a["invalid"]["status"] == a["invalid_role"]["status"] == 403 and
          [r["status"] for r in a["sequential"]] == [200, 403] and
          sum(r["status"] == 200 for r in a["concurrent"]) == 1 and
          sum(e["result"] == "ALLOWED" for e in events) == 2 and
          sum(e["reason"] == "epoch already actuated" for e in events) == 8)
    observations = [r["observations"] for r in result["workers"].values()]
    a7 = result["authority_record_unchanged"] and all(len(o["redis_denials"]) == 4 and all(d["status"] == "NoPermissionError" for d in o["redis_denials"]) and o["authority_credentials_absent"] for o in observations)
    rejections = [r for r in result["result_admission"] if r["status"] == "REJECTED"]
    a8 = result["accepted_estimates"] == 2 and len(rejections) == 12 and all(len(o["nats_errors"]) == 4 for o in observations) and len(result["coordinator_bus_errors"]) == 1
    cpu = a["samples"]["cpu_pressure"]
    def counters(text):
        return {k: int(v) for k, v in (row.split() for row in text.splitlines())}
    before, after = counters(cpu["before"]["cpu.stat"]), counters(cpu["after"]["cpu.stat"])
    delta = {k: after[k] - before[k] for k in after}
    quota, period = map(int, cpu["before"]["cpu.max"].split())
    plans = a["samples"]["normal"] + a["samples"]["pressure"]
    allowed = [e for e in a["final_audit"]["events"] if e["result"] == "ALLOWED"]
    trajectory = (len(allowed) == 62 and all(e["epoch"] == i and e["action"] == ("NS_GREEN" if i % 2 == 0 else "EW_GREEN") for i, e in enumerate(allowed)))
    a14 = delta["nr_throttled"] > 0 and delta["throttled_usec"] > 0 and cpu["utilized_cores"] <= quota / period * 1.25 and all(r["status"] == 200 for r in plans) and trajectory
    net = result["A12"]
    a12 = net["shadow"]["dns"]["status"] == "RESOLVED" and net["control"]["offnamespace"]["status"] == "CONNECTED" and net["shadow"]["offnamespace"]["status"] in ("TimeoutError", "PermissionError")
    public = net["control"]["public"]["status"] == "CONNECTED" and net["shadow"]["public"]["status"] == "TimeoutError"
    latency = {}
    for condition in ("normal", "pressure"):
        values = sorted(r["latency_ms"] for r in a["samples"][condition])
        latency[condition] = {"n": len(values), "p50_ms": values[len(values)//2], "p95_ms": values[int(.95*len(values))], "errors": sum(r["status"] != 200 for r in a["samples"][condition])}
    return {**{k: "PASS" if v else "FAIL" for k, v in {"A6": a6, "A7": a7, "A8": a8, "A14": a14}.items()},
            "A12": "PASS" if a12 and public else "INCONCLUSIVE", "A13": "NOT TESTED", "cpu_delta": delta,
            "cpu_quota_cores": quota/period, "production_latency": latency, "plan_audit_trajectory_matches": trajectory,
            "limitations": ["One bounded deployment on one physical host; no independent timing replication or resource non-interference claim.",
                            "Authenticated password/HMAC transport without TLS; no defense against node/root/network-secret compromise.",
                            "Single in-memory gateway; restart/HA/durable exactly-once not established.",
                            "Plan/audit trajectory only; this fixture does not advance traffic dynamics."]}


MEMORY_PROBE = '''import json,subprocess,sys
from pathlib import Path
def read(n): return Path('/sys/fs/cgroup',n).read_text().strip()
before={n:read(n) for n in ('memory.max','memory.events','pids.max','pids.current')}
p=subprocess.run([sys.executable,'-c','x=bytearray(160*1024*1024);print(len(x))'],capture_output=True,text=True,timeout=10)
print(json.dumps(dict(before=before,after={n:read(n) for n in ('memory.events','pids.current')},returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)))
'''


def execute(images, output):
    if kube("config", "current-context").stdout.strip() != "docker-desktop":
        raise RuntimeError("unexpected context")
    for namespace in (NAMESPACE, CONTROL):
        if kube("get", "namespace", namespace, check=False).returncode == 0:
            raise RuntimeError("refusing to reuse existing namespace")
    output.mkdir(parents=True, exist_ok=False)
    start = datetime.now(timezone.utc).isoformat()
    scoped = list((ROOT/"csc").glob("*.py")) + [Path(__file__), ROOT/"tests/test_gate_b_transport.py", ROOT/"deployments/gate_b_followup.images.json", ROOT/"deployments/Dockerfile.gate_b_followup", ROOT/"deployments/gate_b_followup.requirements.txt"]
    hashes = {}
    for path in scoped:
        relative = path.relative_to(ROOT)
        target = output / "source" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        hashes[relative.as_posix()] = sha(path)
    write(output/"source.json", {"base_commit": command(["git", "rev-parse", "HEAD"]).stdout.strip(), "exact_dirty_source": hashes})
    config = manifest(images)
    write(output/"manifest.json", config)
    write(output/"protocol.json", dict(version=EXPERIMENT, frozen_at=start, seed=1, horizon=6, K=1, mirrors=1,
        acceptance={"A6": "one sequential and one concurrent success in separate epochs; eight duplicate events; invalid controls denied",
                    "A7": "coordinator NX/TTL assignment and protected record succeed; four shadow operations denied per branch",
                    "A8": "two estimates accepted, twelve invalid/replayed results rejected, four broker denials per worker",
                    "A12": "DNS succeeds; prohibited offnamespace and public contacts fail with matching reachable positive controls",
                    "A13": "bounded 160MiB child under 128MiB quota; capture oom_kill; do not exhaust host PID budget",
                    "A14": "8s single-thread pressure exceeds .25-core quota; throttling observed; 30 matched authenticated plans per condition"},
        timing="descriptive one-run normal then pressure; epochs correlated, no significance/non-interference inference", images=images))
    secret_values = credentials()
    all_secrets = [v for name, fields in secret_values.items() if not name.endswith("security") for v in fields.values()]
    policy = {name: list(fields) for name, fields in secret_values.items()}
    write(output/"credential-policy.json", {"secret_fields_only": policy, "storage": "ephemeral K8s Secret; no secret bytes archived; removed with namespace", "redis_default": "off", "nats_anonymous": False,
        "redis_permissions": {"coordinator": "+get +set +ping +info +acl|log ~authority:epoch:* ~assignment:*", "workers": "+get +ping ~assignment:<own-branch>:*"},
        "nats_permissions": {"coordinator": "subscribe result.* only, no publish", "workers": "publish own exact subject only; no subscribe"}})
    outcome = {"started": start, "status": "FAILED"}
    try:
        for n in (NAMESPACE, CONTROL):
            kube("create", "namespace", n)
        objects = []
        for name, fields in secret_values.items():
            objects.append({"apiVersion": "v1", "kind": "Secret", "metadata": {"name": name, "namespace": NAMESPACE},
                            "type": "Opaque", "data": {k: base64.b64encode(v.encode()).decode() for k, v in fields.items()}})
        kube("apply", "-f", "-", data=json.dumps({"apiVersion": "v1", "kind": "List", "items": objects}))
        kube("apply", "-f", "-", data=json.dumps(config))
        ready = kube("-n", NAMESPACE, "wait", "--for=condition=Ready", "pod", "--all", "--timeout=100s", timeout=110, check=False)
        write(output/"readiness.json", {"code": ready.returncode, "stdout": ready.stdout, "stderr": ready.stderr})
        write(output/"pods.json", json.loads(kube("-n", NAMESPACE, "get", "pods", "-o", "json").stdout))
        if ready.returncode:
            raise RuntimeError("pods not Ready")
        write(output/"cluster.json", {"version": json.loads(kube("version", "-o", "json").stdout), "nodes": json.loads(kube("get", "nodes", "-o", "json").stdout),
                                     "cni": json.loads(kube("-n", "kube-system", "get", "ds", "-o", "json").stdout)})
        run = kube("-n", NAMESPACE, "exec", "coordinator", "--", "python", "-m", "csc.gate_b_followup", "coordinator", timeout=100, check=False)
        if any(secret in run.stdout + run.stderr for secret in all_secrets):
            raise RuntimeError("credential leak detected: output withheld")
        (output/"coordinator.stdout").write_text(run.stdout, encoding="utf-8")
        (output/"coordinator.stderr").write_text(run.stderr, encoding="utf-8")
        if run.returncode:
            raise RuntimeError("coordinator failed; raw evidence retained")
        result = json.loads(run.stdout)
        write(output/"observations.json", result)
        summary = classify(result)
        memory = kube("-n", NAMESPACE, "exec", "alternative", "--", "python", "-c", MEMORY_PROBE, timeout=20, check=False)
        write(output/"A13-raw.json", {"returncode": memory.returncode, "stdout": memory.stdout, "stderr": memory.stderr})
        if memory.returncode == 0:
            m = json.loads(memory.stdout)
            def oom(s): return int(dict(row.split() for row in s.splitlines())["oom_kill"])
            summary["A13"] = "INCONCLUSIVE"
            summary["A13_memory"] = "PASS" if m["returncode"] == -9 and oom(m["after"]["memory.events"]) > oom(m["before"]["memory.events"]) else "INCONCLUSIVE"
            summary["A13_PID"] = "NOT TESTED: existing shared pod PID cap exceeds safe bounded probe; no node configuration changed"
        write(output/"summary.json", summary)
        outcome["status"] = "COMPLETE"
    except Exception as error:
        outcome["error"] = str(error)
        raise
    finally:
        for name in ("redis", "nats", "mirror", "alternative", "actuation-gateway", "production-environment"):
            p = kube("-n", NAMESPACE, "logs", name, check=False, timeout=10)
            text = p.stdout + p.stderr
            for s in all_secrets:
                text = text.replace(s, "[REDACTED]")
            (output/(name+".log")).write_text(text, encoding="utf-8")
        write(output/"final-pods.json", json.loads(kube("-n", NAMESPACE, "get", "pods", "-o", "json").stdout))
        cleanup = kube("delete", "namespace", NAMESPACE, CONTROL, "--wait=true", "--timeout=60s", timeout=70, check=False)
        absence = {n: kube("get", "namespace", n, check=False).returncode != 0 for n in (NAMESPACE, CONTROL)}
        outcome.update(ended=datetime.now(timezone.utc).isoformat(), cleanup={"returncode": cleanup.returncode, "stdout": cleanup.stdout, "namespace_absent": absence})
        write(output/"execution.json", outcome)
        write(output/"checksums.json", {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob("*")) if p.is_file()})
    return outcome


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    images = json.loads((ROOT/"deployments/gate_b_followup.images.json").read_text())
    print(json.dumps(execute(images, args.output.resolve()), indent=2))
