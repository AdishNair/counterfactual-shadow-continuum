"""Cross-domain tests exercise the actual worker, gateway and evidence lifecycle."""
from dataclasses import asdict, replace
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
import unittest

from csc import domains
from csc.branches import BranchManager, MultiBranchScheduler, execute_shadow
from csc.cloud_domain import CloudState, CloudEvent, CloudProductionWorld
from csc.contracts import Anchor, Branch, Config, StateCaptureEngine, canonical
from csc.runner import run
from csc.safety import ActuatorGateway, TokenIssuer
from experiments.replay import replay


class DomainTests(unittest.TestCase):
    def config(self, **kwargs):
        return Config(domain_id=domains.CLOUD, execution_mode="asynchronous",
                      duration_epochs=3, warmup_epochs=0, horizon_ticks=3,
                      worker_mode="warm", production_period_s=.04, **kwargs).validate()

    def request(self):
        config = self.config()
        anchor = StateCaptureEngine().capture(CloudState(), "cloud-test", 0)
        branches = MultiBranchScheduler().plan(anchor, config, "cloud-test", 0, "replicas-2")
        events = list(domains.workload(config, "cloud-test"))[:3]
        return {"anchor": anchor.envelope(), "branch": asdict(branches[1]),
                "events": [asdict(e) for e in events], "config": asdict(config)}

    def test_contract_and_foreign_identity(self):
        request = self.request()
        result = execute_shadow(request)
        self.assertEqual(result["provenance"], "ESTIMATED")
        self.assertIn("p99_latency_s", result["metrics"])
        bad = deepcopy(request)
        bad["config"]["domain_id"] = domains.TRAFFIC
        with self.assertRaisesRegex(ValueError, "domain identity"):
            execute_shadow(bad)
        bad = deepcopy(request)
        bad["branch"]["role"] = "PRODUCTION"
        with self.assertRaises(PermissionError):
            execute_shadow(bad)
        bad = deepcopy(request)
        bad["events"][0]["service_times_s"] = [float("nan")]
        with self.assertRaises(ValueError):
            execute_shadow(bad)
        bad = deepcopy(request)
        bad["anchor"]["payload"] += " "
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            execute_shadow(bad)
        with self.assertRaises(ValueError):
            Branch("x", "e", 0, "SHADOW", "NS_GREEN", "hash", 0, 2, domains.CLOUD)

    def test_authority_and_scaling(self):
        config = self.config()
        capability = object()
        world = CloudProductionWorld(CloudState(replicas=1, target_replicas=1), capability, config)
        issuer = TokenIssuer(domain_id=domains.CLOUD)
        gateway = ActuatorGateway(issuer, world, capability, "e")
        branch = Branch("p", "e", 0, "PRODUCTION", "replicas-3", "hash", 0, 2, domains.CLOUD)
        gateway.open_epoch(0, "p")
        before = asdict(world.snapshot_state())
        with self.assertRaises(PermissionError):
            world.apply_plan("replicas-3", object(), "forged")
        self.assertEqual(before, asdict(world.snapshot_state()))
        with self.assertRaises(PermissionError):
            gateway.actuate(issuer.issue(replace(branch, role="SHADOW"), time.time() + 5), branch.action)
        gateway.actuate(issuer.issue(branch, time.time() + 5), branch.action)
        with self.assertRaises(PermissionError):
            gateway.actuate(issuer.issue(branch, time.time() + 5), branch.action)
        rows = [world.step(CloudEvent(str(i), "e", i, i, 0, [.5, .5, .5]), i) for i in range(3)]
        self.assertEqual([r["replicas"] for r in rows], [1, 1, 3])
        self.assertEqual(len(world.audit), 1)
        self.assertTrue(all(r["utilization"] <= 1 for r in rows))

    def test_request_cannot_use_two_replicas_in_one_tick(self):
        cap, config = object(), self.config()
        world = CloudProductionWorld(CloudState(), cap, config)
        world.apply_plan("replicas-2", cap, "test")
        row = world.step(CloudEvent("0", "e", 0, 0, 0, [1.5]), 0)
        self.assertEqual(row["latencies_s"], [])
        self.assertEqual(world.snapshot_state().queue[0]["remaining"], .5)

    def test_cold_warm_same_estimate_and_recycle(self):
        config = self.config(worker_max_tasks=1)
        anchor = Anchor.from_envelope(self.request()["anchor"])
        events = [CloudEvent(**e) for e in self.request()["events"]]
        branches = MultiBranchScheduler().plan(anchor, config, "cloud-test", 0, "replicas-2")[1:]
        outputs = []
        for mode in ("cold", "warm"):
            manager = BranchManager(replace(config, worker_mode=mode))
            try:
                rows = manager.collect(manager.launch(branches, anchor, events))
                self.assertTrue(all(row["status"] == "REPORTED" for row in rows), rows)
                outputs.append([(r["action"], r["trace"], r["metrics"]) for r in rows])
                if mode == "warm":
                    again = [replace(b, branch_id=b.branch_id + "-again") for b in branches]
                    self.assertTrue(all(r["status"] == "REPORTED" for r in manager.collect(manager.launch(again, anchor, events))))
                    self.assertGreater(manager.worker_recycles, 0)
            finally:
                manager.close()
            self.assertTrue(manager.resource_state()["cleanup_complete"])
        self.assertEqual(*outputs)

    def test_same_coordinator_trajectory_and_evidence(self):
        for domain in (domains.TRAFFIC, domains.CLOUD):
            with self.subTest(domain=domain), tempfile.TemporaryDirectory() as output:
                config = replace(self.config(), domain_id=domain)
                path, active = run(config, output, "active")
                _, production = run(replace(config, shadow_count=0, mirror_count=0), output, "production")
                self.assertEqual(active["production_semantic_sha256"], production["production_semantic_sha256"])
                self.assertEqual(active["workload_sha256"], production["workload_sha256"])
                self.assertEqual(active["unauthorized_production_mutations_from_shadow"], 0)
                rows = [json.loads(line) for line in (path / "cfr.jsonl").read_text().splitlines()]
                self.assertEqual(len(rows), 3)
                self.assertTrue(any(row["completed_k"] == 2 for row in rows), rows)
                self.assertTrue(all(row["requested_k"] == 2 for row in rows))
                self.assertTrue(all(b["provenance"] == "ESTIMATED" for row in rows for b in row["branches"][1:]))
                self.assertEqual(replay(path)["trajectory_mismatches"], 0)

    def test_complete_set_capacity_preserves_original_denominator(self):
        from tests.test_async import AsyncTests
        fixture = AsyncTests()
        fixture.setUp()
        fixture.config = replace(fixture.config, admission_policy="complete_set", max_pending_shadow_tasks=1)
        fixture.ledger.config = fixture.config
        fixture.ledger.comparator.config = fixture.config
        fixture.package()
        records = [v for name, v in fixture.store.entries if name == "cfr.jsonl"]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["requested_k"], 1)
        self.assertEqual(records[0]["admitted_k"], 0)
        self.assertEqual(records[0]["completed_k"], 0)
        self.assertEqual(len(records[0]["missing"]), 2)
        self.assertEqual(fixture.manager.requests, [])


if __name__ == "__main__":
    unittest.main()
