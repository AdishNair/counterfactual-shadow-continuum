"""Explicit, finite Docker Desktop pilot deployment; check is read-only."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

NAMESPACE = "csc-cloud-pilot"
IMAGE = "csc-cloud-pilot@sha256:89e730490850154832e4879f0b482f73f591fdf46fddb9d006b8a01944d35d1b"
NODES = {"desktop-control-plane", "desktop-worker", "desktop-worker2"}
REPLICAS = {"production": 2, "mirror": 2, "alternative-low": 1, "alternative-high": 3}
MANIFEST = Path(__file__).resolve().parents[1] / "deployments" / "cloud_pilot.yaml"
KUBECTL = ["kubectl", "--context", "docker-desktop", "--request-timeout=10s"]


def command(args, timeout=20, stdin=None):
    completed = subprocess.run(args, input=stdin, capture_output=True, text=True,
                               timeout=timeout, check=False)
    if completed.returncode:
        raise RuntimeError(f"{args[0]} command failed (exit {completed.returncode})")
    return completed.stdout


def check():
    context = command(["kubectl", "config", "current-context"]).strip()
    if context != "docker-desktop":
        raise RuntimeError("current context must be docker-desktop")
    nodes = json.loads(command(KUBECTL + ["get", "nodes", "-o", "json"]))["items"]
    if {node["metadata"]["name"] for node in nodes} != NODES or len(nodes) != 3:
        raise RuntimeError("expected exactly the three Docker Desktop nodes")
    for node in nodes:
        if not any(item.get("type") == "Ready" and item.get("status") == "True"
                   for item in node.get("status", {}).get("conditions", [])):
            raise RuntimeError("a required node is not Ready")
    images = {}
    for node in sorted(NODES):
        listed = command(["docker", "exec", node, "ctr", "--namespace", "k8s.io", "images", "list", "-q"])
        if IMAGE not in listed.splitlines():
            raise RuntimeError(f"frozen image missing from node {node}")
        images[node] = IMAGE
    existing = command(KUBECTL + ["get", "namespace", NAMESPACE, "--ignore-not-found", "-o", "json"])
    if existing.strip():
        raise RuntimeError("pilot namespace already exists; refusing reuse")
    return {"status": "ready", "context": context, "nodes": sorted(NODES), "node_images": images,
            "namespace": "absent", "topology": "three emulated nodes on one physical host"}


def validate_pods(pods):
    counts = {branch: 0 for branch in REPLICAS}
    counts["coordinator"] = 0
    observed = []
    for pod in pods["items"]:
        spec = pod["spec"]
        labels = pod["metadata"].get("labels", {})
        branch = "coordinator" if labels.get("role") == "coordinator" else labels.get("branch")
        if branch not in counts:
            raise RuntimeError("unexpected pod in pilot namespace")
        counts[branch] += 1
        node = "desktop-control-plane" if branch == "coordinator" else "desktop-worker" if branch == "production" else "desktop-worker2"
        if spec.get("nodeName") != node or spec.get("nodeSelector", {}).get("kubernetes.io/hostname") != node:
            raise RuntimeError("pod placement mismatch")
        if spec.get("automountServiceAccountToken") is not False:
            raise RuntimeError("service account token automount is not disabled")
        account = "csc-pilot-coordinator" if branch == "coordinator" else "csc-pilot-workload"
        if spec.get("serviceAccountName") != account:
            raise RuntimeError("service account mismatch")
        if any(spec.get(flag, False) for flag in ("hostNetwork", "hostPID", "hostIPC")):
            raise RuntimeError("host namespace sharing is forbidden")
        if spec.get("volumes") or spec.get("initContainers") or spec.get("ephemeralContainers"):
            raise RuntimeError("unexpected mount or additional container")
        containers = spec.get("containers", [])
        statuses = pod.get("status", {}).get("containerStatuses", [])
        if len(containers) != 1 or len(statuses) != 1:
            raise RuntimeError("missing or unexpected container identity")
        container, status = containers[0], statuses[0]
        runtime = status.get("imageID", "").removeprefix("docker-pullable://")
        if (container.get("image") != IMAGE or container.get("imagePullPolicy") != "Never"
                or runtime not in (IMAGE, "docker.io/library/" + IMAGE)):
            raise RuntimeError("requested/runtime image identity mismatch")
        security = {**spec.get("securityContext", {}), **container.get("securityContext", {})}
        if (security.get("runAsNonRoot") is not True or security.get("runAsUser") != 10001
                or security.get("runAsGroup") != 10001 or security.get("readOnlyRootFilesystem") is not True
                or security.get("allowPrivilegeEscalation") is not False or security.get("privileged", False)
                or security.get("capabilities", {}).get("drop") != ["ALL"]
                or security.get("capabilities", {}).get("add")
                or security.get("seccompProfile", {}).get("type") != "RuntimeDefault"):
            raise RuntimeError("mandatory security context mismatch")
        if container.get("resources", {}).get("limits") != {"cpu": "500m", "memory": "128Mi"}:
            raise RuntimeError("resource limit mismatch")
        if container.get("volumeMounts") or container.get("envFrom") or any("valueFrom" in env for env in container.get("env", [])):
            raise RuntimeError("unexpected mount or credential source")
        if branch == "coordinator":
            if spec.get("restartPolicy") != "Never" or pod.get("status", {}).get("phase") != "Succeeded":
                raise RuntimeError("coordinator did not terminate successfully")
        elif not status.get("ready"):
            raise RuntimeError("workload container is not Ready")
        observed.append({"pod": pod["metadata"]["name"], "branch": branch, "node": node,
                         "requested_image": container["image"], "runtime_imageID": runtime,
                         "security_context": security, "limits": container["resources"]["limits"]})
    if counts != {**REPLICAS, "coordinator": 1}:
        raise RuntimeError("unexpected replica/pod counts")
    return observed


def run(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    applied = False
    failure = None
    cleanup = "not_needed"
    records = output / "events.jsonl"

    def save(name, value):
        with (output / name).open("x", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, sort_keys=True)

    def event(stage, status):
        with records.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "stage": stage, "status": status}) + "\n")

    try:
        save("preflight.json", check())
        event("preflight", "passed")
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        save("manifest.json", manifest)
        save("source.json", {"runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                              "manifest_sha256": hashlib.sha256(MANIFEST.read_bytes()).hexdigest(), "image": IMAGE})
        base = {**manifest, "items": [item for item in manifest["items"] if item["kind"] != "Job"]}
        job = next(item for item in manifest["items"] if item["kind"] == "Job")
        applied = True  # Partial apply must still trigger cleanup.
        command(KUBECTL + ["apply", "-f", "-"], stdin=json.dumps(base))
        event("workloads_applied", "completed")
        for branch in REPLICAS:
            command(KUBECTL + ["-n", NAMESPACE, "rollout", "status", f"deployment/csc-pilot-{branch}", "--timeout=45s"], timeout=50)
        command(KUBECTL + ["apply", "-f", "-"], stdin=json.dumps(job))
        event("coordinator_applied", "completed")
        command(KUBECTL + ["-n", NAMESPACE, "wait", "--for=condition=complete", "job/csc-pilot-coordinator", "--timeout=125s"], timeout=130)
        event("coordinator", "completed")
    except Exception as error:
        failure = {"class": type(error).__name__, "reason": str(error) if isinstance(error, RuntimeError) else "bounded runner operation failed"}
        event("run", "failed")
    finally:
        if applied:
            try:
                logs = command(KUBECTL + ["-n", NAMESPACE, "logs", "job/csc-pilot-coordinator", "--container=coordinator", "--limit-bytes=524288"])
                with (output / "coordinator.jsonl").open("x", encoding="utf-8") as handle:
                    handle.write(logs)
                pods = json.loads(command(KUBECTL + ["-n", NAMESPACE, "get", "pods", "-o", "json"]))
                save("pods.json", pods)
                save("runtime_identity.json", validate_pods(pods))
                event("runtime_validation", "passed")
            except Exception as error:
                failure = failure or {"class": type(error).__name__, "reason": str(error) if isinstance(error, RuntimeError) else "evidence capture failed"}
                event("runtime_validation", "failed")
            try:
                command(KUBECTL + ["delete", "namespace", NAMESPACE, "--ignore-not-found", "--wait=true", "--timeout=45s"], timeout=50)
                remaining = command(KUBECTL + ["get", "namespace", NAMESPACE, "--ignore-not-found", "-o", "json"])
                if remaining.strip():
                    raise RuntimeError("namespace remains after cleanup")
                cleanup = "passed"
            except Exception:
                cleanup = "failed"
            event("cleanup", cleanup)
        summary = {"status": "passed" if failure is None and cleanup == "passed" else "failed", "failure": failure,
                   "cleanup": cleanup, "image": IMAGE,
                   "limitations": ["Single physical host; emulated node placement only.",
                                   "Configured NetworkPolicies are not enforcement-test evidence.",
                                   "This pilot does not establish operational deployment or counterfactual validity."],
                   "artifact_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                                       for path in output.iterdir() if path.is_file()}}
        save("summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    commands.add_parser("run").add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = check() if args.command == "check" else run(args.output)
    except Exception as error:
        result = {"status": "failed", "error_class": type(error).__name__,
                  "reason": str(error) if isinstance(error, RuntimeError) else "preflight or output creation failed"}
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] in ("ready", "passed") else 1


if __name__ == "__main__":
    sys.exit(main())
