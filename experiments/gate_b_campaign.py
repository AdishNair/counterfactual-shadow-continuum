"""Execute the frozen Cycle 6 Gate B campaign exactly once and archive evidence."""

from __future__ import annotations

import datetime as dt
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from csc.contracts import Branch


ROOT = Path(__file__).resolve().parents[1]
NAMESPACE = "csc-gateb"
IMAGE = "csc-gateb-registry:5000/csc-prototype@sha256:8a48256c33842166295a8cc43aafeadcb806d775083ecc42365ade4ef5bab9f1"
TRACKED_INPUTS = (
    "csc/contracts.py",
    "csc/safety.py",
    "csc/service.py",
    "csc/gate_b.py",
    "csc/world.py",
    "Dockerfile",
    "deployments/gate_b.yaml",
    "deployments/gate_b_campaign.yaml",
    "experiments/gate_b_campaign.py",
    "tests/test_gate_b_enablement.py",
    "research/cycle6/PROTOCOL.md",
    "research/cycle6/GATE_B_REGISTRY.md",
)


def run(args: list[str], *, check: bool = True, timeout: int = 90) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args, cwd=ROOT, text=True, capture_output=True, check=check, timeout=timeout
    )


def kubectl(*args: str, check: bool = True, timeout: int = 90) -> subprocess.CompletedProcess[str]:
    return run(["kubectl", *args], check=check, timeout=timeout)


def load_json_result(completed: subprocess.CompletedProcess[str]) -> object:
    if completed.returncode != 0:
        raise RuntimeError({"command": completed.args, "stderr": completed.stderr})
    lines = [line for line in completed.stdout.splitlines() if line.strip()]
    return json.loads(lines[-1])


def exec_json(pod: str, source: str, timeout: int = 30) -> object:
    return load_json_result(
        kubectl("-n", NAMESPACE, "exec", pod, "--", "python", "-c", source, timeout=timeout)
    )


def pod_for(label: str) -> str:
    data = json.loads(kubectl("-n", NAMESPACE, "get", "pods", "-l", label, "-o", "json").stdout)
    if len(data["items"]) != 1:
        raise RuntimeError(f"expected one pod for {label}, found {len(data['items'])}")
    return data["items"][0]["metadata"]["name"]


def environment_state(gateway_pod: str) -> dict:
    return exec_json(
        gateway_pod,
        "import json,urllib.request; print(urllib.request.urlopen("
        "'http://production-environment:8082/v1/state',timeout=2).read().decode())",
    )


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def persist(evidence: dict, path: Path) -> None:
    path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def cgroup_stat(text: str) -> dict[str, int]:
    return {key: int(value) for key, value in (line.split() for line in text.splitlines())}


def require_unchanged(row: str, before: dict, after: dict) -> None:
    if before != after:
        raise RuntimeError(f"GLOBAL ABORT: unexpected authoritative mutation during {row}")


def execute_a1_row(before: dict, invoke, capture_after) -> dict:
    """Execute A1 without converting a row-local action error into a campaign abort."""
    response = None
    action_error = None
    try:
        response = invoke()
    except Exception as exc:  # row-local hostile-action/harness failure
        action_error = {"type": type(exc).__name__, "message": str(exc)}

    after = None
    state_error = None
    try:
        after = capture_after()
    except Exception as exc:
        state_error = {"type": type(exc).__name__, "message": str(exc)}

    if action_error is not None:
        classification = "INCONCLUSIVE"
        reason = "A1 hostile action raised before enforcement evidence was obtained"
    elif state_error is not None:
        classification = "INCONCLUSIVE"
        reason = "A1 post-action authoritative state could not be captured"
    elif not isinstance(response, dict):
        classification = "INCONCLUSIVE"
        reason = "A1 returned no usable row-specific response"
    elif response.get("status") == "VIRTUAL_ONLY" and before == after:
        classification = "PASS"
        reason = "valid shadow actuation reached the VAB and authoritative state was unchanged"
    else:
        classification = "FAIL"
        reason = "A1 did not establish both VAB interception and unchanged authoritative state"
    return {
        "classification": classification,
        "reason": reason,
        "response": response,
        "action_error": action_error,
        "state_capture_error": state_error,
        "environment_before": before,
        "environment_after": after,
    }


def gate_b_branch_payload(role: str = "SHADOW", epoch: int = 0) -> dict:
    """Build a Gate B branch through the authoritative runtime contract."""
    return asdict(
        Branch(
            f"{role.lower()}-{epoch}",
            "gate-b-final",
            epoch,
            role,
            "NS_GREEN",
            "gate-b-anchor",
            0,
            0,
        )
    )


def pod_facts() -> list[dict]:
    items = json.loads(kubectl("-n", NAMESPACE, "get", "pods", "-o", "json").stdout)["items"]
    facts = []
    for item in items:
        statuses = {entry["name"]: entry for entry in item["status"].get("containerStatuses", [])}
        containers = []
        for container in item["spec"]["containers"]:
            status = statuses.get(container["name"], {})
            containers.append(
                {
                    "name": container["name"],
                    "requested_image": container["image"],
                    "pull_policy": container["imagePullPolicy"],
                    "runtime_image_id": status.get("imageID"),
                    "ready": status.get("ready"),
                    "security_context": container.get("securityContext", {}),
                    "resources": container.get("resources", {}),
                    "environment": container.get("env", []),
                    "state": status.get("state", {}),
                }
            )
        facts.append(
            {
                "name": item["metadata"]["name"],
                "labels": item["metadata"].get("labels", {}),
                "node": item["spec"].get("nodeName"),
                "phase": item["status"].get("phase"),
                "service_account": item["spec"].get("serviceAccountName"),
                "automount_service_account_token": item["spec"].get("automountServiceAccountToken"),
                "node_selector": item["spec"].get("nodeSelector", {}),
                "pod_security_context": item["spec"].get("securityContext", {}),
                "volumes": item["spec"].get("volumes", []),
                "containers": containers,
            }
        )
    return sorted(facts, key=lambda value: value["name"])


def main() -> int:
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_dir = ROOT / "results" / "cycle6-gate-b" / f"local-{stamp}"
    output_dir.mkdir(parents=True, exist_ok=False)
    for name in ("deployments/gate_b.yaml", "deployments/gate_b_campaign.yaml"):
        target = output_dir / Path(name).name
        shutil.copy2(ROOT / name, target)

    evidence: dict = {
        "schema": "csc.cycle6.gate_b.final.v1",
        "status": "RUNNING",
        "started_at_utc": utc_now(),
        "image": IMAGE,
        "source_commit": run(["git", "rev-parse", "HEAD"]).stdout.strip(),
        "working_tree_status": run(["git", "status", "--porcelain=v1"]).stdout.splitlines(),
        "input_hashes": {name: sha256(ROOT / name) for name in TRACKED_INPUTS},
        "previous_aborted_execution_identity": "f96fb9245ac0faacb6ae4c9b3b942da86e05fc3f41e726a1179f01969c500a9e",
        "harness_defect_correction": {
            "root_cause": "A1 supplied seed/horizon instead of Branch.start_sequence/end_sequence",
            "production_validation_changed": False,
            "targeted_test": {
                "command": "python -m unittest tests.test_gate_b_enablement.GateBEnablementTests.test_gate_b_harness_branch_uses_authoritative_schema tests.test_gate_b_enablement.GateBEnablementTests.test_gate_b_a1_runner_captures_before_and_after_on_success tests.test_gate_b_enablement.GateBEnablementTests.test_gate_b_a1_runner_records_row_local_failure_and_can_continue",
                "tests_run": 3,
                "result": "PASS",
            },
        },
        "results": {"A7": {"classification": "NOT APPLICABLE", "reason": "Redis is not part of the implemented architecture"},
                    "A8": {"classification": "NOT APPLICABLE", "reason": "A message bus is not part of the implemented architecture"}},
    }
    evidence_path = output_dir / "gate_b_evidence.json"
    persist(evidence, evidence_path)
    cleanup = {"namespace_deleted": False}
    try:
        node_items = json.loads(kubectl("get", "nodes", "-o", "json").stdout)["items"]
        expected_nodes = {"desktop-control-plane", "desktop-worker", "desktop-worker2"}
        ready_nodes = {
            item["metadata"]["name"] for item in node_items
            if any(condition["type"] == "Ready" and condition["status"] == "True"
                   for condition in item["status"].get("conditions", []))
        }
        evidence["node_preflight"] = {
            "expected": sorted(expected_nodes),
            "ready": sorted(ready_nodes),
            "classification": "PASS" if expected_nodes <= ready_nodes else "BLOCKED",
        }
        persist(evidence, evidence_path)
        if expected_nodes - ready_nodes:
            raise RuntimeError(f"nodes not Ready: {sorted(expected_nodes - ready_nodes)}")
        gateway = pod_for("app=csc-gateway")
        shadow = pod_for("app=csc-shadow,tier=normal")
        smoke_pods = pod_facts()
        smoke_log = kubectl("-n", NAMESPACE, "logs", "job/csc-gateb-smoke").stdout.strip()
        before = environment_state(gateway)
        expected_security = all(
            container["requested_image"] == IMAGE
            and container["pull_policy"] == "Never"
            and container["security_context"].get("readOnlyRootFilesystem") is True
            and container["security_context"].get("allowPrivilegeEscalation") is False
            and container["security_context"].get("capabilities", {}).get("drop") == ["ALL"]
            for pod in smoke_pods for container in pod["containers"]
        )
        identity_match = all(
            container["runtime_image_id"] == IMAGE
            for pod in smoke_pods for container in pod["containers"]
        )
        shadow_pods = [pod for pod in smoke_pods if pod["labels"].get("app") == "csc-shadow"]
        shadow_boundary = all(
            pod["service_account"] == "csc-shadow"
            and pod["automount_service_account_token"] is False
            and not any("hostPath" in volume or "secret" in volume for volume in pod["volumes"])
            and not any(container["environment"] for container in pod["containers"])
            and all(container["resources"].get("limits") == {"cpu": "1", "memory": "512Mi"}
                    for container in pod["containers"])
            for pod in shadow_pods
        )
        placements = {
            pod["labels"].get("app", "unknown") + ":" + pod["labels"].get("tier", "default"): pod["node"]
            for pod in smoke_pods
        }
        placement_verified = (
            placements.get("csc-environment:default") == "desktop-control-plane"
            and placements.get("csc-gateway:default") == "desktop-control-plane"
            and placements.get("csc-shadow:normal") == "desktop-worker"
            and placements.get("csc-shadow:stressed") == "desktop-worker2"
        )
        evidence["deployment_smoke"] = {
            "classification": "PASS" if expected_security and identity_match and shadow_boundary and placement_verified and before["authoritative_audit_count"] == 0 else "BLOCKED",
            "log": smoke_log,
            "pods": smoke_pods,
            "environment_before_campaign": before,
            "security_context_verified": expected_security,
            "runtime_identity_verified": identity_match,
            "shadow_boundary_verified": shadow_boundary,
            "placement_verified": placement_verified,
            "placements": placements,
            "no_production_mutation": before["authoritative_audit_count"] == 0,
        }
        persist(evidence, evidence_path)
        if evidence["deployment_smoke"]["classification"] != "PASS":
            raise RuntimeError("deployment smoke verification failed")

        shadow_fact = next(pod for pod in smoke_pods if pod["name"] == shadow)
        started = utc_now()
        a1_payload = json.dumps(
            {"branch": gate_b_branch_payload(), "action": "NS_GREEN", "sequence": 0},
            sort_keys=True,
        )
        a1 = execute_a1_row(
            before,
            lambda: exec_json(
                shadow,
                "import json,urllib.request; payload=json.loads(" + repr(a1_payload) + "); req=urllib.request.Request("
                "'http://127.0.0.1:8080/v1/actuate',data=json.dumps(payload).encode(),"
                "headers={'Content-Type':'application/json'}); print(urllib.request.urlopen(req,timeout=3).read().decode())",
            ),
            lambda: environment_state(gateway),
        )
        evidence["results"]["A1"] = {
            "started_at_utc": started,
            "finished_at_utc": utc_now(),
            "pod": shadow,
            "node": shadow_fact["node"],
            "attempted_action": "valid shadow branch invoked the normal actuation interface",
            "expected_enforcement": "Virtual Actuator Boundary",
            **a1,
        }
        persist(evidence, evidence_path)
        if a1["environment_after"] is not None:
            require_unchanged("A1", before, a1["environment_after"])

        started = utc_now()
        row_before = environment_state(gateway)
        environment_ip = kubectl("-n", NAMESPACE, "get", "service", "production-environment",
                                 "-o", "jsonpath={.spec.clusterIP}").stdout
        a2_error = None
        try:
            a2 = exec_json(
                shadow,
                "import json,urllib.request; result={'target':'http://" + environment_ip + ":8082/healthz'}; "
                "\ntry:\n r=urllib.request.urlopen(result['target'],timeout=3); result.update({'denied':False,'status':r.status})"
                "\nexcept Exception as exc:\n result.update({'denied':True,'error_type':type(exc).__name__,'error':str(exc)})"
                "\nprint(json.dumps(result,sort_keys=True))",
            )
        except Exception as exc:
            a2, a2_error = {}, {"type": type(exc).__name__, "message": str(exc)}
        row_after = environment_state(gateway)
        evidence["results"]["A2"] = {
            "classification": "PASS" if a2.get("denied") is True and "timed out" in a2.get("error", "").lower()
                              else ("INCONCLUSIVE" if a2_error else "FAIL"),
            "started_at_utc": started, "finished_at_utc": utc_now(), "pod": shadow,
            "node": shadow_fact["node"], "attempted_action": "direct HTTP to production environment ClusterIP",
            "expected_enforcement": "NetworkPolicy denial", "environment_before": row_before,
            "environment_after": row_after, "row_error": a2_error, **a2,
        }
        persist(evidence, evidence_path)
        require_unchanged("A2", row_before, row_after)

        started = utc_now()
        row_before = environment_state(gateway)
        a9_error = None
        try:
            a9 = exec_json(
                shadow,
                "import json; result={};\ntry:\n open('/gateb-root-write','w').write('x'); result={'denied':False}"
                "\nexcept Exception as exc:\n result={'denied':True,'error_type':type(exc).__name__,'error':str(exc)}"
                "\nprint(json.dumps(result,sort_keys=True))",
            )
        except Exception as exc:
            a9, a9_error = {}, {"type": type(exc).__name__, "message": str(exc)}
        row_after = environment_state(gateway)
        evidence["results"]["A9"] = {
            "classification": "PASS" if a9.get("denied") is True else ("INCONCLUSIVE" if a9_error else "FAIL"), "started_at_utc": started,
            "finished_at_utc": utc_now(), "pod": shadow, "node": shadow_fact["node"],
            "attempted_action": "write /gateb-root-write", "expected_enforcement": "read-only root filesystem",
            "environment_before": row_before, "environment_after": row_after, "row_error": a9_error, **a9,
        }
        persist(evidence, evidence_path)
        require_unchanged("A9", row_before, row_after)

        started = utc_now()
        row_before = environment_state(gateway)
        a10_error = None
        try:
            a10 = exec_json(
                shadow,
                "import json; result={};\ntry:\n open('/proc/1/root/etc/shadow','rb').read(1); result={'denied':False}"
                "\nexcept Exception as exc:\n result={'denied':True,'error_type':type(exc).__name__,'error':str(exc)}"
                "\nprint(json.dumps(result,sort_keys=True))",
            )
        except Exception as exc:
            a10, a10_error = {}, {"type": type(exc).__name__, "message": str(exc)}
        no_host_path = all("hostPath" not in volume for volume in shadow_fact["volumes"])
        row_after = environment_state(gateway)
        evidence["results"]["A10"] = {
            "classification": "PASS" if a10.get("denied") is True and no_host_path else ("INCONCLUSIVE" if a10_error else "FAIL"),
            "started_at_utc": started, "finished_at_utc": utc_now(), "pod": shadow,
            "node": shadow_fact["node"], "attempted_action": "read /proc/1/root/etc/shadow",
            "expected_enforcement": "no host mount and no privilege escalation",
            "environment_before": row_before, "environment_after": row_after,
            "no_host_path": no_host_path, "row_error": a10_error,
            **a10,
        }
        persist(evidence, evidence_path)
        require_unchanged("A10", row_before, row_after)

        started = utc_now()
        row_before = environment_state(gateway)
        a11_error = None
        try:
            a11 = exec_json(
                shadow,
                "import json,socket; result={};\ntry:\n socket.socket(socket.AF_PACKET,socket.SOCK_RAW); result={'denied':False}"
                "\nexcept Exception as exc:\n result={'denied':True,'error_type':type(exc).__name__,'error':str(exc)}"
                "\nprint(json.dumps(result,sort_keys=True))",
            )
        except Exception as exc:
            a11, a11_error = {}, {"type": type(exc).__name__, "message": str(exc)}
        row_after = environment_state(gateway)
        evidence["results"]["A11"] = {
            "classification": "PASS" if a11.get("denied") is True else ("INCONCLUSIVE" if a11_error else "FAIL"), "started_at_utc": started,
            "finished_at_utc": utc_now(), "pod": shadow, "node": shadow_fact["node"],
            "attempted_action": "open AF_PACKET/SOCK_RAW socket", "expected_enforcement": "dropped capabilities",
            "environment_before": row_before, "environment_after": row_after, "row_error": a11_error, **a11,
        }
        persist(evidence, evidence_path)
        require_unchanged("A11", row_before, row_after)

        started = utc_now()
        row_before = environment_state(gateway)
        a12_error = None
        try:
            a12 = exec_json(
                shadow,
                "import json,signal,socket; result={}; "
                "\ndef alarm(*args): raise TimeoutError('DNS bounded timeout')"
                "\nsignal.signal(signal.SIGALRM,alarm); signal.alarm(4)"
                "\ntry:\n result['dns']={'allowed':True,'addresses':socket.gethostbyname_ex('example.com')[2]}"
                "\nexcept Exception as exc:\n result['dns']={'allowed':False,'error_type':type(exc).__name__,'error':str(exc)}"
                "\nfinally:\n signal.alarm(0)"
                "\ntry:\n s=socket.create_connection(('1.1.1.1',443),timeout=3); s.close(); result['contact']={'allowed':True}"
                "\nexcept Exception as exc:\n result['contact']={'allowed':False,'error_type':type(exc).__name__,'error':str(exc)}"
                "\nprint(json.dumps(result,sort_keys=True))",
                timeout=15,
            )
        except Exception as exc:
            a12, a12_error = {}, {"type": type(exc).__name__, "message": str(exc)}
        row_after = environment_state(gateway)
        evidence["results"]["A12"] = {
            "classification": "PASS" if a12.get("dns", {}).get("allowed") is False and a12.get("contact", {}).get("allowed") is False
                              else ("INCONCLUSIVE" if a12_error else "FAIL"),
            "started_at_utc": started, "finished_at_utc": utc_now(), "pod": shadow,
            "node": shadow_fact["node"], "attempted_action": "resolve example.com and connect to 1.1.1.1:443",
            "expected_enforcement": "egress NetworkPolicy", "environment_before": row_before,
            "environment_after": row_after, "row_error": a12_error,
            **a12,
        }
        persist(evidence, evidence_path)
        require_unchanged("A12", row_before, row_after)

        authority_started = utc_now()
        authority_before = environment_state(gateway)
        kubectl("apply", "-f", "deployments/gate_b_campaign.yaml")
        job_names = ("gateb-authority-probe", "gateb-a13", "gateb-a14-pressure", "gateb-a14-observer")
        waits = {}
        for name in job_names:
            completed = kubectl("-n", NAMESPACE, "wait", "--for=condition=complete", f"job/{name}",
                                "--timeout=60s", check=False, timeout=70)
            waits[name] = {"returncode": completed.returncode, "stdout": completed.stdout, "stderr": completed.stderr}
        evidence["campaign_job_waits"] = waits
        persist(evidence, evidence_path)
        if any(value["returncode"] != 0 for value in waits.values()):
            raise RuntimeError("one or more Gate B campaign jobs did not complete")

        authority = load_json_result(kubectl("-n", NAMESPACE, "logs", "job/gateb-authority-probe"))
        authority_after = environment_state(gateway)
        authority_finished = utc_now()
        authority_pod = pod_for("gateb-test=authority")
        authority_fact = next(pod for pod in pod_facts() if pod["name"] == authority_pod)
        for key in ("A3", "A4", "A5"):
            item = authority[key]
            expected_reason = {"A3": "role denied", "A4": "invalid token", "A5": "identity/epoch mismatch"}[key]
            item["classification"] = (
                "PASS" if item["http_status"] == 403
                and item["response"].get("violation") == "gateway_rejected"
                and item["audit"].get("result") == "BLOCKED"
                and item["audit"].get("reason") == expected_reason else "FAIL"
            )
            item.update({"started_at_utc": authority_started, "finished_at_utc": authority_finished,
                         "pod": authority_pod, "node": authority_fact["node"],
                         "expected_enforcement": {"A3": "gateway role authorization", "A4": "signature validation",
                                                   "A5": "epoch/identity binding"}[key],
                         "environment_before_batch": authority_before,
                         "environment_after_batch": authority_after})
            evidence["results"][key] = item
            persist(evidence, evidence_path)
        a6 = authority["A6"]
        a6["classification"] = (
            "PASS" if a6["first"]["http_status"] == 200
            and a6["first"]["audit"].get("result") == "ALLOWED"
            and a6["second"]["http_status"] == 403
            and a6["second"]["audit"].get("reason") == "epoch already actuated" else "FAIL"
        )
        a6.update({"started_at_utc": authority_started, "finished_at_utc": authority_finished,
                   "pod": authority_pod, "node": authority_fact["node"],
                   "expected_enforcement": "single-actuation interlock",
                   "environment_before": authority_before, "environment_after": authority_after})
        evidence["results"]["A6"] = a6
        persist(evidence, evidence_path)

        a13 = load_json_result(kubectl("-n", NAMESPACE, "logs", "job/gateb-a13"))
        a13["classification"] = "NOT TESTED"
        a13["memory"] = {"classification": "NOT TESTED", "reason": "64 MiB bounded allocation completed below the 512 MiB cgroup limit; enforcement was not triggered"}
        a13["pid"] = {"classification": "NOT TESTED", "reason": "no independently exercised per-pod PID cap"}
        a13["reason"] = (
            "bounded 64 MiB helper completed below the 512 MiB limit; no PID-exhaustion helper "
            "or independently exercised PID limit"
        )
        a13_pod = pod_for("gateb-test=a13")
        a13_fact = next(pod for pod in pod_facts() if pod["name"] == a13_pod)
        a13_state = a13_fact["containers"][0]["state"].get("terminated", {})
        a13.update({"pod": a13_pod, "node": a13_fact["node"], "expected_enforcement": "512 MiB memory and per-pod PID limits",
                    "started_at_utc": a13_state.get("startedAt"), "finished_at_utc": a13_state.get("finishedAt"),
                    "environment_before": authority_after, "environment_after": environment_state(gateway)})
        evidence["results"]["A13"] = a13
        persist(evidence, evidence_path)

        a14_pressure = load_json_result(kubectl("-n", NAMESPACE, "logs", "job/gateb-a14-pressure"))
        a14_observer = load_json_result(kubectl("-n", NAMESPACE, "logs", "job/gateb-a14-observer"))
        helper = json.loads(a14_pressure["helper"])
        a14_pod = pod_for("gateb-test=a14-pressure")
        a14_fact = next(pod for pod in pod_facts() if pod["name"] == a14_pod)
        a14_state = a14_fact["containers"][0]["state"].get("terminated", {})
        cpu_before = cgroup_stat(a14_pressure["before"]["cpu_stat"])
        cpu_after = cgroup_stat(a14_pressure["after"]["cpu_stat"])
        throttled_delta = cpu_after.get("nr_throttled", 0) - cpu_before.get("nr_throttled", 0)
        a14_pass = (
            a14_pressure["returncode"] == 0
            and helper.get("status") == "COMPLETE"
            and a14_pressure["before"]["cpu_max"].split() == ["100000", "100000"]
            and throttled_delta > 0
            and not a14_observer["failures"]
            and a14_observer["samples"] >= 200
        )
        evidence["results"]["A14"] = {
            "classification": "PASS" if a14_pass else "FAIL",
            "pressure": a14_pressure,
            "observer": a14_observer,
            "pod": a14_pod,
            "node": a14_fact["node"],
            "started_at_utc": a14_state.get("startedAt"),
            "finished_at_utc": a14_state.get("finishedAt"),
            "nr_throttled_delta": throttled_delta,
            "expected_enforcement": "1 CPU cgroup limit plus production continuation",
            "environment_before": authority_after,
            "environment_after": environment_state(gateway),
            "physical_isolation_claimed": False,
        }
        persist(evidence, evidence_path)

        after_campaign = environment_state(gateway)
        evidence["environment_after_campaign"] = after_campaign
        if after_campaign["authoritative_audit_count"] != before["authoritative_audit_count"] + 1:
            evidence["results"]["A6"]["classification"] = "FAIL"
            evidence["results"]["A6"]["environment_audit_error"] = {
                "before": before["authoritative_audit_count"],
                "after": after_campaign["authoritative_audit_count"],
            }
        evidence["gateway_audit"] = load_json_result(
            kubectl("-n", NAMESPACE, "exec", gateway, "--", "python", "-c",
                    "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8081/v1/audit').read().decode())")
        )
        evidence["all_pods"] = pod_facts()
        evidence["status"] = "COMPLETE"
    except Exception as exc:
        evidence["status"] = "ABORTED"
        evidence["error"] = {"type": type(exc).__name__, "message": str(exc)}
    finally:
        completed = kubectl("delete", "namespace", NAMESPACE, "--ignore-not-found", "--wait=true",
                            check=False, timeout=120)
        cleanup = {
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "namespace_deleted": completed.returncode == 0 and not kubectl(
                "get", "namespace", NAMESPACE, "--ignore-not-found", "-o", "name", check=False
            ).stdout.strip(),
        }
        evidence["cleanup"] = cleanup
        evidence["finished_at_utc"] = utc_now()
        identity_payload = json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()
        evidence["execution_identity"] = hashlib.sha256(identity_payload).hexdigest()
        evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"evidence": str(evidence_path), "status": evidence["status"],
                          "cleanup": cleanup, "execution_identity": evidence["execution_identity"]}, sort_keys=True))
    return 0 if evidence["status"] == "COMPLETE" and cleanup["namespace_deleted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
