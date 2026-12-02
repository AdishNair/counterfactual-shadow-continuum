"""Separate bounded A13 probe; observer and child are disposable, no credentials."""
import argparse
import copy
import json
from pathlib import Path

from experiments.gate_b_followup import ROOT, kube, manifest, sha, write

NAMESPACE = "csc-gateb-memory"
SOURCE = '''import json,subprocess,sys
from pathlib import Path
def read(n): return Path('/sys/fs/cgroup',n).read_text().strip()
before={n:read(n) for n in ('memory.max','memory.events','pids.max','pids.current')}
print(json.dumps(dict(stage='before',cgroup=before)),flush=True)
child="from pathlib import Path;Path('/proc/self/oom_score_adj').write_text('1000');x=bytearray(160*1024*1024);print(len(x))"
p=subprocess.run([sys.executable,'-c',child],capture_output=True,text=True,timeout=12)
print(json.dumps(dict(stage='after',cgroup={n:read(n) for n in ('memory.events','pids.current')},returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),flush=True)
'''


def execute(output):
    if kube("get", "namespace", NAMESPACE, check=False).returncode == 0:
        raise RuntimeError("namespace already exists")
    output.mkdir(parents=True, exist_ok=False)
    images = json.loads((ROOT/"deployments/gate_b_followup.images.json").read_text())
    pod = copy.deepcopy(next(o for o in manifest(images)["items"] if o["kind"] == "Pod" and o["metadata"]["name"] == "alternative"))
    pod["metadata"] = dict(name="memory-probe", namespace=NAMESPACE, labels={"app": "memory-probe"})
    spec = pod["spec"]
    spec["nodeSelector"] = {"kubernetes.io/hostname": "desktop-worker2"}
    spec["activeDeadlineSeconds"] = 30
    c = spec["containers"][0]
    c.update(name="probe", command=["python", "-c", SOURCE], env=[])
    c.pop("readinessProbe")
    config = {"apiVersion": "v1", "kind": "List", "items": [
        {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": NAMESPACE}}, pod,
        {"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy", "metadata": {"name": "deny-all", "namespace": NAMESPACE},
         "spec": {"podSelector": {}, "policyTypes": ["Ingress", "Egress"], "ingress": [], "egress": []}}]}
    write(output/"protocol-and-manifest.json", {"manifest": config, "source_sha256": sha(__file__), "reason": "first memory probe lost observer (exec137); explicitly raise child OOM score, preserve external pod status", "acceptance": "child SIGKILL with increased cgroup oom_kill counter under exact 128MiB quota"})
    try:
        kube("apply", "-f", "-", data=json.dumps(config))
        wait = kube("-n", NAMESPACE, "wait", "--for=jsonpath={.status.phase}=Succeeded", "pod/memory-probe", "--timeout=35s", timeout=40, check=False)
        logs = kube("-n", NAMESPACE, "logs", "memory-probe", check=False)
        (output/"raw.jsonl").write_text(logs.stdout)
        pods = json.loads(kube("-n", NAMESPACE, "get", "pod", "memory-probe", "-o", "json").stdout)
        write(output/"pod.json", pods)
        rows = [json.loads(line) for line in logs.stdout.splitlines()]
        status = "INCONCLUSIVE"
        if len(rows) == 2:
            before, after = [dict(line.split() for line in row["cgroup"]["memory.events"].splitlines()) for row in rows]
            if (rows[0]["cgroup"]["memory.max"] == "134217728" and rows[1]["returncode"] == -9 and
                    int(after["oom_kill"]) > int(before["oom_kill"]) and wait.returncode == 0):
                status = "PASS"
        write(output/"summary.json", dict(memory=status, PID="NOT TESTED", pod_phase=pods["status"]["phase"], observer_exit=wait.returncode))
    finally:
        p = kube("delete", "namespace", NAMESPACE, "--wait=true", "--timeout=60s", timeout=70, check=False)
        write(output/"cleanup.json", dict(returncode=p.returncode, namespace_absent=kube("get", "namespace", NAMESPACE, check=False).returncode != 0))
        write(output/"checksums.json", {p.name: sha(p) for p in output.iterdir() if p.is_file()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    execute(parser.parse_args().output.resolve())
