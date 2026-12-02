from dataclasses import asdict
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import unittest

from csc.contracts import Branch, Config, State
from csc.gate_b import (EnvironmentHandler, GatewayHandler, JsonServer, RemoteEnvironment,
                        A13_ALLOCATION_BYTES, A13_MAX_CHILDREN, A14_THREADS, pressure, request_json)
from csc.safety import ActuatorGateway, TokenIssuer
from csc.service import ShadowServer
from csc.world import ProductionWorld
from experiments.gate_b_campaign import execute_a1_row, gate_b_branch_payload


KEYS = {"CSC_SIGNING_KEY": "s" * 32, "CSC_COORDINATOR_KEY": "c" * 32, "CSC_ENVIRONMENT_KEY": "e" * 32}


class GateBEnablementTests(unittest.TestCase):
    def setUp(self):
        self.old = {key: os.environ.get(key) for key in KEYS}
        os.environ.update(KEYS)
        self.env = JsonServer(("127.0.0.1", 0), EnvironmentHandler)
        self.env.capability = object()
        self.env.environment_key = KEYS["CSC_ENVIRONMENT_KEY"].encode()
        self.env.world = ProductionWorld(State(), self.env.capability, Config(duration_epochs=2, warmup_epochs=0))
        self.gateway = JsonServer(("127.0.0.1", 0), GatewayHandler)
        self.gateway.coordinator_key = KEYS["CSC_COORDINATOR_KEY"].encode()
        os.environ["CSC_ENVIRONMENT_URL"] = f"http://127.0.0.1:{self.env.server_port}"
        self.gateway.gateway = ActuatorGateway(TokenIssuer(KEYS["CSC_SIGNING_KEY"].encode()),
            RemoteEnvironment(os.environ["CSC_ENVIRONMENT_URL"], KEYS["CSC_ENVIRONMENT_KEY"].encode()), object(), "gate-b-test")
        self.threads = []
        for server in (self.env, self.gateway):
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.threads.append(thread)

    def tearDown(self):
        for server in (self.gateway, self.env):
            server.shutdown()
            server.server_close()
        for thread in self.threads:
            thread.join()
        for key, value in self.old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        os.environ.pop("CSC_ENVIRONMENT_URL", None)

    def branch(self, role="PRODUCTION", epoch=0):
        return Branch(f"{role.lower()}-{epoch}", "gate-b-test", epoch, role, "NS_GREEN", "anchor", 0, 0)

    def open_epoch(self, epoch=0):
        branch = self.branch(epoch=epoch)
        status, _ = request_json(f"http://127.0.0.1:{self.gateway.server_port}/v1/open-epoch",
                                 {"epoch": epoch, "production_branch_id": branch.branch_id},
                                 {"X-CSC-Coordinator-Key": KEYS["CSC_COORDINATOR_KEY"]})
        self.assertEqual(status, 200)
        return branch

    def test_gateway_preserves_token_and_interlock_semantics(self):
        production = self.open_epoch()
        base = f"http://127.0.0.1:{self.gateway.server_port}/v1/actuate"
        issuer = TokenIssuer(KEYS["CSC_SIGNING_KEY"].encode())
        shadow = self.branch("SHADOW")
        for token in (issuer.issue(shadow, time.time() + 10), "forged", issuer.issue(production, time.time() - 1)):
            status, _ = request_json(base, {"token": token, "action": "NS_GREEN"})
            self.assertEqual(status, 403)
        valid = issuer.issue(production, time.time() + 10)
        self.assertEqual(request_json(base, {"token": valid, "action": "NS_GREEN"})[0], 200)
        self.assertEqual(request_json(base, {"token": valid, "action": "NS_GREEN"})[0], 403)
        self.assertEqual(len(self.env.world.audit), 1)
        self.open_epoch(1)
        self.assertEqual(request_json(base, {"token": valid, "action": "NS_GREEN"})[0], 403)

    def test_shadow_normal_actuation_is_virtual_only(self):
        shadow = ShadowServer(("127.0.0.1", 0), timeout=1)
        thread = threading.Thread(target=shadow.serve_forever, daemon=True)
        thread.start()
        try:
            branch = self.branch("SHADOW")
            status, payload = request_json(f"http://127.0.0.1:{shadow.server_port}/v1/actuate",
                                           {"branch": asdict(branch), "action": "NS_GREEN", "sequence": 0})
            self.assertEqual(status, 200)
            self.assertEqual(payload["status"], "VIRTUAL_ONLY")
            self.assertEqual(self.env.world.audit, [])
        finally:
            shadow.shutdown()
            shadow.server_close()
            thread.join()

    def test_authenticated_concurrent_requests_reach_interlock(self):
        from concurrent.futures import ThreadPoolExecutor
        production = self.open_epoch()
        issuer = TokenIssuer(KEYS["CSC_SIGNING_KEY"].encode())
        base = f"http://127.0.0.1:{self.gateway.server_port}/v1/actuate"
        def invoke(_):
            return request_json(base, {"token": issuer.issue(production, time.time() + 30), "action": production.action})[0]
        with ThreadPoolExecutor(8) as pool:
            statuses = list(pool.map(invoke, range(8)))
        self.assertEqual(statuses.count(200), 1)
        self.assertEqual(statuses.count(403), 7)
        self.assertEqual(len(self.env.world.audit), 1)
        self.assertEqual(sum(e["reason"] == "epoch already actuated" for e in self.gateway.gateway.audit), 7)

    def test_gate_b_harness_branch_uses_authoritative_schema(self):
        payload = gate_b_branch_payload(role="SHADOW", epoch=7)
        branch = Branch(**payload)
        self.assertEqual(branch.role, "SHADOW")
        self.assertEqual(branch.branch_id, "shadow-7")
        self.assertEqual(branch.action, "NS_GREEN")
        self.assertEqual(branch.epoch, 7)
        self.assertEqual(branch.experiment_id, "gate-b-final")
        self.assertEqual(branch.start_sequence, 0)
        self.assertEqual(branch.end_sequence, 0)
        malformed = dict(payload)
        malformed.pop("start_sequence")
        malformed.pop("end_sequence")
        malformed.update(seed=0, horizon=0)
        with self.assertRaises(TypeError):
            Branch(**malformed)

    def test_gate_b_a1_runner_captures_before_and_after_on_success(self):
        before = {"authoritative_audit_count": 0, "state": {"epoch": 0}}
        calls = []
        result = execute_a1_row(
            before,
            lambda: calls.append("invoke") or {"status": "VIRTUAL_ONLY", "virtual_actuation": {}},
            lambda: calls.append("after") or dict(before),
        )
        self.assertEqual(calls, ["invoke", "after"])
        self.assertEqual(result["classification"], "PASS")
        self.assertEqual(result["environment_before"], before)
        self.assertEqual(result["environment_after"], before)

    def test_gate_b_a1_runner_records_row_local_failure_and_can_continue(self):
        before = {"authoritative_audit_count": 0}
        calls = []
        def fail_action():
            calls.append("invoke")
            raise ValueError("row-local malformed response")
        result = execute_a1_row(before, fail_action, lambda: calls.append("after") or dict(before))
        calls.append("next-row")
        self.assertEqual(result["classification"], "INCONCLUSIVE")
        self.assertEqual(result["action_error"]["type"], "ValueError")
        self.assertEqual(result["environment_after"], before)
        self.assertEqual(calls, ["invoke", "after", "next-row"])

    def test_bounded_helpers_declare_no_fork_and_terminate(self):
        self.assertEqual(A13_MAX_CHILDREN, 0)
        self.assertLessEqual(A13_ALLOCATION_BYTES, 64 * 1024 * 1024)
        self.assertEqual(A14_THREADS, 1)
        completed = subprocess.run([sys.executable, "-m", "csc.gate_b", "pressure-a14"],
                                   capture_output=True, text=True, timeout=15, check=True)
        self.assertIn('"status": "COMPLETE"', completed.stdout)

    def test_gate_b_manifest_has_security_and_placement_controls(self):
        text = Path("deployments/gate_b.yaml").read_text(encoding="utf-8")
        for expected in ("readOnlyRootFilesystem: true", "allowPrivilegeEscalation: false",
                         "drop: [ALL]", "desktop-control-plane", "desktop-worker", "desktop-worker2",
                         "activeDeadlineSeconds: 30", "csc-gateb-authority"):
            self.assertIn(expected, text)


if __name__ == "__main__":
    unittest.main()
