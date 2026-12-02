import contextlib
import copy
import io
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from csc import faculty_demo as demo
from csc.compare import utility
from csc.contracts import Config
from experiments import faculty_demo as launcher


def call_main(argv, stdin=None, env=None):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), mock.patch.dict("os.environ", env or {}, clear=False):
        if stdin is not None:
            with mock.patch("sys.stdin", io.StringIO(json.dumps(stdin))):
                code = demo.main(argv)
        else:
            code = demo.main(argv)
    return code, out.getvalue()


def get(url, method="GET", data=None):
    request = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


class FacultyDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prepared = demo.prepare("test-run")
        cls.results = {request["branch"]["branch_id"]: demo.worker(request)
                       for request in cls.prepared["worker_requests"]
                       if request["branch"]["role"] != "PRODUCTION"}
        cls.compared = demo.compare({"prepared": cls.prepared, "branches": cls.results})

    def test_prepare_is_bounded_deterministic_production_only_commit(self):
        prepared = self.prepared
        self.assertEqual(copy.deepcopy(prepared), demo.prepare("test-run"))
        self.assertEqual((prepared["status"], prepared["epoch"], prepared["horizon_ticks"]),
                         ("PREPARED", 0, 40))
        self.assertEqual(prepared["random_seed"], demo.SEED)
        self.assertEqual(prepared["production"]["branch"]["action"], "replicas-2")
        self.assertEqual(prepared["production"]["plans_committed"], 1)
        self.assertEqual(len(prepared["production"]["gateway_audit"]), 1)
        self.assertEqual(prepared["production"]["gateway_audit"][0]["result"], "ALLOWED")
        self.assertEqual(len(prepared["production"]["world_audit"]), 1)
        self.assertEqual(prepared["production"]["world_audit"][0]["correlation_id"],
                         "faculty-test-run:0:J1-0-PRODUCTION-0")
        self.assertEqual(prepared["production"]["snapshot_before"]["state_version"], 0)
        self.assertEqual(prepared["production"]["snapshot_after"]["state_version"], 40)
        metrics = prepared["production"]["metrics"]
        self.assertTrue(set(demo.CLOUD_METRIC_KEYS) <= set(metrics))
        expected = utility(metrics, Config(**prepared["config"]))
        self.assertEqual(prepared["production"]["utility"], expected)
        self.assertLess(expected, 0)
        self.assertEqual(len(prepared["worker_requests"]), 4)
        self.assertEqual([r["branch"]["role"] for r in prepared["worker_requests"]],
                         ["PRODUCTION", "MIRROR", "SHADOW", "SHADOW"])
        self.assertTrue(all(r["fault"] == "none" for r in prepared["worker_requests"]))
        self.assertNotIn("token", json.dumps(prepared["worker_requests"]))

    def test_worker_and_compare_success(self):
        self.assertEqual(self.compared["status"], "COMPLETE")
        self.assertEqual(self.compared["production"]["action"], "replicas-2")
        mirror = next(p for p in self.compared["predictions"] if p["role"] == "MIRROR")
        self.assertEqual(mirror["branch_id"], self.compared["mirror_branch_id"])
        self.assertEqual(mirror["advantage_vs_mirror"], 0)
        self.assertTrue(all(p["utility"] < 0 for p in self.compared["predictions"]))
        for prediction in self.compared["predictions"]:
            self.assertAlmostEqual(prediction["advantage_vs_mirror"],
                                   prediction["utility"] - mirror["utility"], places=9)
        self.assertIn(self.compared["best_candidate"]["role"], ("SHADOW",))
        self.assertEqual(self.compared["best_candidate"]["branch_id"],
                         max((p for p in self.compared["predictions"] if p["role"] == "SHADOW"),
                             key=lambda p: p["advantage_vs_mirror"])["branch_id"])
        advisory = self.compared["advisory"]
        self.assertEqual(advisory["decision"], "ABSTAIN")
        self.assertIsNone(advisory["proposed_action"])
        self.assertFalse(advisory["automatic_actuation"])
        self.assertIn("uncalibrated", advisory["reason"])

    def test_compare_ignores_null_production_slot_and_rejects_production_result(self):
        production_id = self.prepared["production"]["branch"]["branch_id"]
        with_null = {**self.results, production_id: None}
        self.assertEqual(demo.compare({"prepared": self.prepared,
                                       "branches": with_null})["status"], "COMPLETE")
        with_authority = {**self.results, production_id: self.prepared["production"]["outcome"]}
        with self.assertRaises(PermissionError):
            demo.compare({"prepared": self.prepared, "branches": with_authority})

    def test_worker_rejects_production_identity(self):
        request = self.prepared["worker_requests"][0]
        self.assertEqual(request["branch"]["role"], "PRODUCTION")
        with self.assertRaises(PermissionError):
            demo.worker(request)
        code, output = call_main(["worker"], env={"CSC_WORKER_REQUEST": json.dumps(request)})
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(output)["status"], "ERROR")

    def test_worker_injected_fault_exits_nonzero(self):
        request = copy.deepcopy(self.prepared["worker_requests"][1])
        request["fault"] = "crash"
        with self.assertRaises(RuntimeError):
            demo.worker(request)
        code, output = call_main(["worker"], env={"CSC_WORKER_REQUEST": json.dumps(request)})
        self.assertEqual(code, 1)
        self.assertIn("injected branch crash", json.loads(output)["error"])

    def test_compare_rejects_missing_foreign_malformed_and_stale(self):
        branch_ids = sorted(self.results)
        cases = []
        missing = dict(self.results)
        del missing[branch_ids[0]]
        cases.append((missing, "missing worker evidence"))
        absent = dict(self.results)
        absent[branch_ids[0]] = None
        cases.append((absent, "missing worker evidence"))
        foreign = dict(self.results)
        foreign[branch_ids[0]] = self.prepared["production"]["outcome"]
        cases.append((foreign, "duplicate or foreign worker identity"))
        malformed = dict(self.results)
        malformed[branch_ids[1]] = "not a result"
        cases.append((malformed, "malformed worker result"))
        stale = copy.deepcopy(self.results)
        stale[branch_ids[1]]["epoch"] = 1
        cases.append((stale, "stale worker identity"))
        stale_anchor = copy.deepcopy(self.results)
        stale_anchor[branch_ids[1]]["anchor_hash"] = "0" * 64
        cases.append((stale_anchor, "stale worker identity"))
        duplicate = dict(self.results)
        duplicate[branch_ids[2]] = self.results[branch_ids[1]]
        cases.append((duplicate, "duplicate or foreign worker identity"))
        for branches, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    demo.compare({"prepared": self.prepared, "branches": branches})

    def test_compare_rejects_foreign_branch_and_duplicate_prepared_identity(self):
        other = demo.prepare("other-run")
        other_results = {r["branch"]["branch_id"]: demo.worker(r)
                         for r in other["worker_requests"]
                         if r["branch"]["role"] != "PRODUCTION"}
        foreign_key = next(iter(other_results))
        with self.assertRaisesRegex(ValueError, "stale worker identity"):
            demo.compare({"prepared": self.prepared,
                          "branches": {**self.results, foreign_key: other_results[foreign_key]}})
        tampered = copy.deepcopy(self.prepared)
        tampered["worker_requests"][2] = copy.deepcopy(tampered["worker_requests"][1])
        with self.assertRaisesRegex(ValueError, "duplicate prepared branch identity"):
            demo.compare({"prepared": tampered, "branches": self.results})

    def test_cli_prepare_and_compare_emit_single_line_json(self):
        code, output = call_main(["prepare", "cli-run"])
        self.assertEqual(code, 0)
        self.assertEqual(output.count("\n"), 1)
        prepared = json.loads(output)
        self.assertEqual(prepared["run_id"], "cli-run")
        results = {request["branch"]["branch_id"]: demo.worker(request)
                   for request in prepared["worker_requests"]
                   if request["branch"]["role"] != "PRODUCTION"}
        code, output = call_main(["compare"], stdin={"prepared": prepared, "branches": results})
        self.assertEqual(code, 0)
        self.assertEqual(output.count("\n"), 1)
        self.assertEqual(json.loads(output)["status"], "COMPLETE")
        code, output = call_main(["compare"], stdin={"prepared": prepared, "branches": {}})
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(output)["status"], "ERROR")

    def test_read_only_server(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            console, data = root / "console", root / "data"
            console.mkdir()
            data.mkdir()
            (console / "index.html").write_text("<html>console</html>", encoding="utf-8")
            (console / "console.css").write_text("body{}", encoding="utf-8")
            (console / "console.js").write_text("console.log(1)", encoding="utf-8")
            server = demo.make_server("127.0.0.1", 0, console_dir=console, data_dir=data)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_address[1]}"
            try:
                status, body = get(base + "/healthz")
                self.assertEqual((status, json.loads(body)), (200, {"status": "ok"}))
                status, body = get(base + "/api/demo")
                self.assertEqual((status, json.loads(body)), (200, demo.EMPTY_STATE))
                (data / "latest.json").write_text(json.dumps({"run_id": "latest"}), encoding="utf-8")
                status, body = get(base + "/api/demo?path=../secret")
                self.assertEqual((status, json.loads(body)), (200, {"run_id": "latest"}))
                self.assertEqual(get(base + "/")[0], 200)
                self.assertEqual(get(base + "/console.css")[1], b"body{}")
                self.assertEqual(get(base + "/console.js")[1], b"console.log(1)")
                self.assertEqual(get(base + "/../secret")[0], 404)
                self.assertEqual(get(base + "/artifact/secret")[0], 404)
                self.assertEqual(get(base + "/healthz", method="POST", data=b"{}")[0], 405)
                (data / "latest.json").write_text("{", encoding="utf-8")
                self.assertEqual(get(base + "/api/demo")[0], 503)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(5)


class RemoteModeTests(unittest.TestCase):
    IMAGE = "registry.example.com/csc/faculty@sha256:" + "a" * 64

    def test_remote_image_requires_digest_pin(self):
        self.assertEqual(launcher.validate_remote_image(self.IMAGE), self.IMAGE)
        invalid = (launcher.IMAGE, "csc-faculty:local-20261119",
                   "registry.example.com/csc/faculty:latest",
                   "registry.example.com/csc/faculty@sha256:" + "A" * 64,
                   "registry.example.com/csc/faculty@sha256:" + "a" * 63)
        for image in invalid:
            with self.subTest(image=image):
                with self.assertRaises(ValueError):
                    launcher.validate_remote_image(image)

    def test_remote_preflight_rejects_missing_context(self):
        with mock.patch.object(launcher, "command", return_value=mock.Mock(stdout="")) as execute:
            with self.assertRaisesRegex(RuntimeError, "context unavailable"):
                launcher.preflight("missing-context", self.IMAGE)
        execute.assert_called_once_with(["kubectl", "config", "get-contexts", "missing-context", "-o", "name"])

    def test_invalid_remote_image_fails_before_apply_or_any_command(self):
        with mock.patch.object(launcher, "command") as execute:
            with self.assertRaises(ValueError):
                launcher.cluster("remote-context", "csc-faculty:local-20261119")
            with self.assertRaises(ValueError):
                launcher.run("kubernetes", context="remote-context", image="csc-faculty:local-20261119")
        execute.assert_not_called()

    def test_remote_cluster_uses_supplied_context_without_docker_import(self):
        calls = []

        def execute(argv, **options):
            calls.append(argv)
            if argv[:4] == ["kubectl", "config", "get-contexts", "remote-context"]:
                return mock.Mock(stdout="remote-context\n")
            return mock.Mock(stdout="")

        with mock.patch.object(launcher, "command", side_effect=execute), \
                mock.patch.object(launcher.subprocess, "run") as docker_exec:
            self.assertEqual(launcher.cluster("remote-context", self.IMAGE), self.IMAGE)

        self.assertTrue(all(argv[0] == "kubectl" for argv in calls))
        self.assertIn(["kubectl", "--context", "remote-context", "--request-timeout=15s", "apply",
                       "-f", "deployments/faculty-kubernetes.json"], calls)
        self.assertFalse(any("docker" in argv for argv in calls))
        docker_exec.assert_not_called()

    def test_default_cluster_keeps_docker_desktop_image_import(self):
        calls = []

        def execute(argv, **options):
            calls.append(argv)
            if argv == ["kubectl", "config", "current-context"]:
                return mock.Mock(stdout="docker-desktop\n")
            if argv[:3] == ["docker", "image", "inspect"]:
                return mock.Mock(stdout="sha256:localid\n")
            if argv[:3] == ["docker", "save", "-o"]:
                Path(argv[3]).write_bytes(b"image")
                return mock.Mock(stdout="")
            return mock.Mock(stdout="")

        with mock.patch.object(launcher, "command", side_effect=execute), \
                mock.patch.object(launcher.subprocess, "run",
                                  return_value=mock.Mock(returncode=0, stderr=b"")) as docker_exec:
            self.assertEqual(launcher.cluster(), "sha256:localid")

        self.assertIn(launcher.KUBE + ["apply", "-f", "deployments/faculty-kubernetes.json"], calls)
        self.assertTrue(any(argv[:3] == ["docker", "save", "-o"] and argv[-1] == launcher.IMAGE
                            for argv in calls))
        docker_exec.assert_called_once()
        self.assertEqual(docker_exec.call_args.args[0][:3], ["docker", "exec", "-i"])

    def test_remote_job_specs_use_supplied_image_and_omit_local_node(self):
        request = demo.prepare("remote-spec")["worker_requests"][1]
        local = launcher.job_spec("local-job", "run", request)["spec"]["template"]["spec"]
        remote = launcher.job_spec("remote-job", "run", request, image=self.IMAGE)["spec"]["template"]["spec"]
        self.assertEqual(local["nodeSelector"], {"kubernetes.io/hostname": launcher.NODE})
        self.assertNotIn("nodeSelector", remote)
        self.assertEqual(local["containers"][0]["image"], launcher.IMAGE)
        self.assertEqual(local["containers"][0]["imagePullPolicy"], "Never")
        self.assertEqual(remote["containers"][0]["image"], self.IMAGE)
        self.assertEqual(remote["containers"][0]["imagePullPolicy"], "IfNotPresent")
        self.assertEqual(remote["serviceAccountName"], "shadow")
        self.assertFalse(remote["automountServiceAccountToken"])


class RunSpecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = launcher.load_spec()

    def test_fixed_spec_loads_and_replays_identical_sequence(self):
        spec = self.spec
        self.assertEqual(spec["schema"], launcher.SPEC_SCHEMA)
        self.assertEqual(spec["sources"], launcher.SOURCE_HASHES)
        self.assertEqual(spec["image"], launcher.RUN_SPEC["image"])
        self.assertEqual(spec["cluster"], launcher.RUN_SPEC["cluster"])
        self.assertEqual(spec["workload"], launcher.RUN_SPEC["workload"])
        self.assertEqual(spec["budget"], launcher.RUN_SPEC["budget"])
        self.assertEqual(spec["safety"], launcher.RUN_SPEC["safety"])
        self.assertEqual(spec["metrics"]["measured_http"]["denominator"],
                         "attempted_requests_including_errors")

        workload = launcher.materialize_workload(spec)
        self.assertEqual(len(workload["warmup"]), 5)
        self.assertEqual(len(workload["measured"]), 30)
        self.assertEqual((workload["iterations"], workload["concurrency"],
                          workload["deadline_seconds"]), (50000, 4, 3))
        records = workload["warmup"] + workload["measured"]
        identifiers = [record["request_id"] for record in records]
        self.assertEqual(len(identifiers), len(set(identifiers)))
        self.assertTrue(all(record["payload"].isascii() for record in records))
        self.assertEqual(workload, launcher.materialize_workload(spec))
        sequences = [launcher.request_sequence(spec, count)
                     for count in spec["workload"]["replica_configurations"]]
        self.assertEqual(sequences[0], sequences[1])
        self.assertEqual(sequences[0], sequences[2])

    def test_spec_rejects_unknown_missing_count_image_and_source_hash(self):
        missing = copy.deepcopy(self.spec)
        del missing["image"]
        unknown = copy.deepcopy(self.spec)
        unknown["extra"] = True
        count = copy.deepcopy(self.spec)
        count["workload"]["measured_requests"] = 29
        image = copy.deepcopy(self.spec)
        image["image"] = "ghcr.io/adishnair/csc-faculty:latest"
        source = copy.deepcopy(self.spec)
        source["sources"]["csc/cloud_pilot.py"] = "0" * 64
        for spec in (missing, unknown, count, image):
            with self.subTest(spec=spec):
                with self.assertRaises(ValueError):
                    launcher.validate_spec(spec)
        with self.assertRaisesRegex(ValueError, "source hash"):
            launcher.verify_sources(source)

    def test_materialization_rejects_non_ascii_payload_and_duplicate_ids(self):
        with mock.patch.object(launcher, "request_payload", return_value="csc-caf\u00e9"):
            with self.assertRaisesRegex(ValueError, "non-ASCII"):
                launcher.materialize_workload(self.spec)
        with mock.patch.object(launcher, "request_id", return_value="faculty-same"):
            with self.assertRaisesRegex(ValueError, "duplicate"):
                launcher.materialize_workload(self.spec)

    def test_spec_cli_emits_workload_without_external_commands(self):
        out = io.StringIO()
        with mock.patch.object(launcher, "command") as execute, \
                mock.patch("sys.argv", ["faculty_demo", "spec"]), \
                contextlib.redirect_stdout(out):
            launcher.main()
        execute.assert_not_called()
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["spec"], self.spec)
        self.assertEqual(len(payload["workload"]["warmup"]), 5)
        self.assertEqual(len(payload["workload"]["measured"]), 30)


class CloudContractTests(unittest.TestCase):
    IMAGE = launcher.RUN_SPEC["image"]

    def test_authoritative_objects_are_fixed_and_restricted(self):
        deployment, service = launcher.workload_objects(
            launcher.CLOUD_NAMESPACE, launcher.AUTHORITATIVE, self.IMAGE, 2)
        self.assertEqual(deployment["spec"]["replicas"], 2)
        pod = deployment["spec"]["template"]["spec"]
        container = pod["containers"][0]
        self.assertFalse(pod["automountServiceAccountToken"])
        self.assertTrue(pod["securityContext"]["runAsNonRoot"])
        self.assertEqual(pod["securityContext"]["seccompProfile"]["type"], "RuntimeDefault")
        self.assertEqual(container["command"], launcher.PILOT_COMMAND)
        self.assertTrue(container["securityContext"]["readOnlyRootFilesystem"])
        self.assertFalse(container["securityContext"]["allowPrivilegeEscalation"])
        self.assertEqual(container["securityContext"]["capabilities"]["drop"], ["ALL"])
        self.assertEqual(container["resources"]["requests"], {"cpu": "25m", "memory": "24Mi"})
        self.assertEqual(container["resources"]["limits"], {"cpu": "500m", "memory": "96Mi"})
        self.assertEqual(service["spec"]["type"], "ClusterIP")

    def test_reference_trials_are_sequential_and_keep_errors_in_denominator(self):
        spec = launcher.load_spec()
        workload = launcher.materialize_workload(spec)
        calls = []

        def execute(argv, **kwargs):
            calls.append(argv)
            if "events" in argv:
                return mock.Mock(stdout='{"items": []}')
            return mock.Mock(stdout="")

        attempts = [{"elapsed_ms": float(i + 1), "success": i != 0}
                    for i in range(spec["workload"]["measured_requests"])]
        attempt_iter = iter(attempts * 3)

        def work(_kube, _namespace, _service, request, **_kwargs):
            if request in workload["warmup"]:
                return {"elapsed_ms": 1.0, "success": True}
            return next(attempt_iter)

        with mock.patch.object(launcher, "owned_namespace"), \
                mock.patch.object(launcher, "command", side_effect=execute), \
                mock.patch.object(launcher, "capture_workload",
                                  side_effect=lambda _k, _n, _x: {"ready_replicas":
                                      1 + sum(1 for call in calls if "scale" in call), "pods": []}), \
                mock.patch.object(launcher, "forwarded_http_work", side_effect=work):
            result = launcher.reference_trials(["kubectl"], self.IMAGE, spec, workload)

        self.assertEqual([item["replicas"] for item in result["replica_configurations"]], [1, 2, 3])
        self.assertEqual(result["cleanup"], "passed")
        for item in result["replica_configurations"]:
            self.assertEqual(item["summary"]["attempted"], 30)
            self.assertEqual(item["summary"]["successful"], 29)
            self.assertEqual(item["summary"]["errors"], 1)
            self.assertEqual(item["summary"]["success_rate"], 29 / 30)
            self.assertEqual(item["summary"]["p95_ms_all_attempts"], 29.0)
        scales = [call[-1] for call in calls if "scale" in call]
        self.assertEqual(scales, ["--replicas=2", "--replicas=3"])

    def test_fault_comparison_refuses_missing_worker_evidence(self):
        prepared = demo.prepare("cloud-fault-test")
        requests = [request for request in prepared["worker_requests"]
                    if request["branch"]["role"] != "PRODUCTION"]
        results = {request["branch"]["branch_id"]: demo.worker(request) for request in requests[:-1]}
        results[requests[-1]["branch"]["branch_id"]] = None
        with self.assertRaisesRegex(ValueError, "missing worker evidence"):
            demo.compare({"prepared": prepared, "branches": results})

    def test_port_forward_always_terminates_owned_process(self):
        process = mock.Mock()
        process.poll.return_value = None
        process.wait.return_value = 0
        with mock.patch.object(launcher, "_free_port", return_value=12345), \
                mock.patch.object(launcher.subprocess, "Popen", return_value=process), \
                mock.patch.object(launcher.socket, "create_connection") as connection:
            connection.return_value.__enter__.return_value = mock.Mock()
            with launcher.port_forward(["kubectl"], "ns", "service") as port:
                self.assertEqual(port, 12345)
        process.terminate.assert_called_once()
        process.wait.assert_called_once_with(timeout=5)

    def test_cloud_rejects_frozen_input_mismatch_before_mutation(self):
        with mock.patch.object(launcher, "preflight") as preflight, \
                mock.patch.object(launcher, "ensure_authoritative") as mutate:
            with self.assertRaisesRegex(ValueError, "cloud image"):
                launcher.cloud_run("normal", "csc-oci", "ghcr.io/x/y@sha256:" + "a" * 64)
        preflight.assert_not_called()
        mutate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
