import copy
import unittest
from concurrent.futures import ThreadPoolExecutor

from csc.contracts import State, StateCaptureEngine, canonical, digest
from csc.gate_b_transport import ResultInbox, evaluate, signed, subject


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.a = dict(experiment="fixture", epoch=2, branch="alternative", role="SHADOW", action="EW_GREEN",
                      anchor=StateCaptureEngine().capture(State(), "fixture", 2).envelope(), inputs=[[1, 0]] * 6)
        self.a["input_hash"] = digest(self.a["inputs"])
        self.key = b"k" * 32
        self.inbox = ResultInbox("fixture", {"alternative": self.a}, {"alternative": self.key})
        self.p, self.trace, self.virtual = evaluate(self.a)
        self.topic = subject("fixture", "alternative")

    def send(self, p=None, key=None, topic=None):
        return self.inbox.receive(topic or self.topic, canonical(signed(p or self.p, key or self.key)))["status"]

    def test_valid_virtual_result_and_replay(self):
        self.assertEqual(len(self.trace), 6)
        self.assertTrue(all(r["result"] == "VIRTUAL_ONLY" for r in self.virtual))
        self.assertEqual(self.send(), "ACCEPTED_ESTIMATE")
        self.assertEqual(self.send(), "REJECTED")

    def test_assignment_and_identity_denials(self):
        for name, value in (("epoch", 1), ("epoch", True), ("role", "PRODUCTION"), ("action", "NS_GREEN"),
                            ("anchor", "wrong"), ("input_hash", "wrong"), ("provenance", "OBSERVED"), ("branch", "mirror")):
            p = dict(self.p, **{name: value})
            self.assertEqual(self.send(p), "REJECTED", name)
        self.assertEqual(self.send(key=b"x" * 32), "REJECTED")
        self.assertEqual(self.send(topic="csc.fixture.result.mirror"), "REJECTED")
        self.assertEqual(len(self.inbox.accepted), 0)

    def test_malformed_and_nonfinite(self):
        for data in (b"{}", b"[]", b"broken", b'{"payload":{},"payload":{},"mac":""}', b"NaN", b"x" * 32769):
            self.assertEqual(self.inbox.receive(self.topic, data)["status"], "REJECTED")
        p = copy.deepcopy(self.p)
        p["metrics"]["mean_queue"] = -1
        self.assertEqual(self.send(p), "REJECTED")

    def test_concurrent_duplicate_admission(self):
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(lambda _: self.send(), range(8)))
        self.assertEqual(results.count("ACCEPTED_ESTIMATE"), 1)
        self.assertEqual(results.count("REJECTED"), 7)

    def test_manifest_credentials_and_quota(self):
        from experiments.gate_b_followup import manifest
        config = manifest(dict(app="app@sha256:fixture", redis="redis@sha256:fixture", nats="nats@sha256:fixture"))
        pods = {o["metadata"]["name"]: o for o in config["items"] if o["kind"] == "Pod"}
        for branch in ("mirror", "alternative"):
            spec = pods[branch]["spec"]
            self.assertFalse(spec["automountServiceAccountToken"])
            container = spec["containers"][0]
            refs = [e["valueFrom"]["secretKeyRef"]["name"] for e in container["env"] if "valueFrom" in e]
            self.assertEqual(set(refs), {branch + "-credentials"})
            self.assertEqual(container["resources"]["limits"]["cpu"], "250m")


if __name__ == "__main__":
    unittest.main()
