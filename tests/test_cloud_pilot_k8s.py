import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from experiments.cloud_pilot_k8s import IMAGE, MANIFEST, NODES, REPLICAS, check, run, validate_pods


class CloudPilotKubernetesTests(unittest.TestCase):
    def manifest(self):
        return json.loads(MANIFEST.read_text(encoding="utf-8"))["items"]

    def pods(self):
        pods = []
        for item in self.manifest():
            if item["kind"] not in ("Deployment", "Job"):
                continue
            for index in range(item["spec"].get("replicas", 1)):
                pod = copy.deepcopy(item["spec"]["template"])
                pod["metadata"]["name"] = f'{item["metadata"]["name"]}-{index}'
                pod["spec"]["nodeName"] = pod["spec"]["nodeSelector"]["kubernetes.io/hostname"]
                pod["status"] = {"phase": "Succeeded" if item["kind"] == "Job" else "Running",
                                 "containerStatuses": [{"imageID": IMAGE, "ready": item["kind"] != "Job"}]}
                pods.append(pod)
        return {"items": pods}

    def fake_commands(self, fault=None, cleanup_fail=False):
        namespace_reads = 0

        def fake(args, **kwargs):
            nonlocal namespace_reads
            stdout = ""
            if args[:3] == ["kubectl", "config", "current-context"]:
                stdout = "other" if fault == "context" else "docker-desktop"
            elif args[0] == "docker":
                stdout = "missing" if fault == "image" else IMAGE + "\n"
            elif "nodes" in args:
                names = sorted(NODES) if fault != "nodes" else ["desktop-worker"]
                stdout = json.dumps({"items": [{"metadata": {"name": name}, "status": {"conditions": [{"type": "Ready", "status": "False" if fault == "ready" else "True"}]}} for name in names]})
            elif "get" in args and "namespace" in args:
                namespace_reads += 1
                stdout = "{}" if fault == "namespace" or (cleanup_fail and namespace_reads > 1) else ""
            elif "pods" in args:
                stdout = json.dumps(self.pods())
            elif "logs" in args:
                stdout = '{"kind":"summary","exit_code":0}\n'
            elif "delete" in args and cleanup_fail:
                raise subprocess.TimeoutExpired(args, kwargs["timeout"])
            return subprocess.CompletedProcess(args, 0, stdout, "")
        return fake

    def test_manifest_invariants(self):
        items = self.manifest()
        workloads = [item for item in items if item["kind"] == "Deployment"]
        self.assertEqual({item["spec"]["template"]["metadata"]["labels"]["branch"]: item["spec"]["replicas"] for item in workloads}, REPLICAS)
        services = [item for item in items if item["kind"] == "Service"]
        self.assertEqual({item["metadata"]["name"] for item in services}, {"csc-pilot-" + branch for branch in REPLICAS})
        for item in services:
            self.assertEqual(item["spec"]["ports"][0]["port"], 8090)
        accounts = [item for item in items if item["kind"] == "ServiceAccount"]
        self.assertEqual(len(accounts), 2)
        self.assertTrue(all(item["automountServiceAccountToken"] is False for item in accounts))
        job = next(item for item in items if item["kind"] == "Job")
        self.assertEqual(job["spec"]["activeDeadlineSeconds"], 120)
        self.assertEqual(job["spec"]["backoffLimit"], 0)
        self.assertEqual(job["spec"]["template"]["spec"]["containers"][0]["command"][-6:], ["--requests", "30", "--iterations", "20000", "--timeout", "5"])
        policies = {item["metadata"]["name"]: item["spec"] for item in items if item["kind"] == "NetworkPolicy"}
        self.assertEqual(policies["default-deny"], {"podSelector": {}, "policyTypes": ["Ingress", "Egress"]})
        ingress = policies["workload-from-coordinator"]["ingress"]
        self.assertEqual(ingress, [{"from": [{"podSelector": {"matchLabels": {"role": "coordinator"}}}], "ports": [{"protocol": "TCP", "port": 8090}]}])
        dns = policies["coordinator-egress"]["egress"][1]
        self.assertEqual(dns["to"][0]["podSelector"]["matchLabels"], {"k8s-app": "kube-dns"})
        self.assertEqual(dns["ports"], [{"protocol": "UDP", "port": 53}, {"protocol": "TCP", "port": 53}])
        self.assertEqual(len(validate_pods(self.pods())), 9)

    def test_preflight_is_read_only_and_checks_all_nodes(self):
        with patch("experiments.cloud_pilot_k8s.subprocess.run", side_effect=self.fake_commands()) as calls:
            result = check()
        self.assertEqual(result["status"], "ready")
        commands = [call.args[0] for call in calls.call_args_list]
        self.assertEqual(len([args for args in commands if args[0] == "docker"]), 3)
        self.assertFalse(any("apply" in args or "delete" in args for args in commands))

    def test_preflight_refuses_invalid_environment(self):
        for fault in ("context", "nodes", "ready", "image", "namespace"):
            with self.subTest(fault=fault), patch("experiments.cloud_pilot_k8s.subprocess.run", side_effect=self.fake_commands(fault)) as calls:
                with self.assertRaises(RuntimeError):
                    check()
                self.assertFalse(any("apply" in call.args[0] for call in calls.call_args_list))

    def test_runtime_refuses_identity_security_and_placement_changes(self):
        for field in ("image", "security", "placement"):
            pods = self.pods()
            pod = pods["items"][0]
            if field == "image":
                pod["status"]["containerStatuses"][0]["imageID"] = "unverified"
            elif field == "security":
                pod["spec"]["containers"][0]["securityContext"]["allowPrivilegeEscalation"] = True
            else:
                pod["spec"]["nodeName"] = "desktop-worker2"
            with self.assertRaises(RuntimeError):
                validate_pods(pods)

    def test_runtime_accepts_only_exact_canonical_frozen_reference(self):
        pods = self.pods()
        status = pods["items"][0]["status"]["containerStatuses"][0]
        for prefix in ("", "docker-pullable://"):
            status["imageID"] = prefix + "docker.io/library/" + IMAGE
            self.assertEqual(len(validate_pods(pods)), 9)
        for reference in ("example.com/" + IMAGE, "other@" + IMAGE.split("@")[1],
                          "docker.io/library/" + IMAGE[:-1] + "0"):
            status["imageID"] = reference
            with self.assertRaises(RuntimeError):
                validate_pods(pods)

    def test_run_captures_once_and_cleans_up(self):
        with tempfile.TemporaryDirectory() as directory, patch("experiments.cloud_pilot_k8s.subprocess.run", side_effect=self.fake_commands()) as calls:
            output = Path(directory) / "new"
            result = run(output)
            self.assertEqual(result["status"], "passed")
            self.assertEqual(result["cleanup"], "passed")
            self.assertTrue((output / "runtime_identity.json").exists())
            self.assertEqual(sum("logs" in call.args[0] for call in calls.call_args_list), 1)
            self.assertEqual(sum("delete" in call.args[0] for call in calls.call_args_list), 1)
            with self.assertRaises(FileExistsError):
                run(output)

    def test_cleanup_failure_is_visible(self):
        with tempfile.TemporaryDirectory() as directory, patch("experiments.cloud_pilot_k8s.subprocess.run", side_effect=self.fake_commands(cleanup_fail=True)):
            result = run(Path(directory) / "new")
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["cleanup"], "failed")


if __name__ == "__main__":
    unittest.main()
