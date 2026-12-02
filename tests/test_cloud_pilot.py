import hashlib
import http.client
import json
import os
import threading
import unittest
from unittest.mock import patch

from csc.cloud_pilot import MAX_RESPONSE, PilotServer


class CloudPilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {"CSC_PILOT_BRANCH": "mirror", "HOSTNAME": "fixture-1"}):
            cls.server = PilotServer(("127.0.0.1", 0))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, body=None, path="/v1/work", method="POST"):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            connection.request(method, path, body=raw, headers={"Content-Type": "application/json"})
            response = connection.getresponse()
            payload = response.read()
            self.assertLessEqual(len(payload), MAX_RESPONSE)
            self.assertEqual(int(response.getheader("Content-Length")), len(payload))
            return response.status, json.loads(payload)
        finally:
            connection.close()

    def test_health_and_deterministic_work(self):
        status, health = self.request(method="GET", path="/healthz")
        self.assertEqual(status, 200)
        self.assertEqual(health, {"status": "ready", "role": "CPU_WORKLOAD", "branch": "mirror", "instance": "fixture-1"})
        request = {"request_id": "r1", "payload": "hello", "iterations": 3}
        expected = b"hello"
        for _ in range(3):
            expected = hashlib.sha256(expected).digest()
        for _ in range(2):
            status, result = self.request(request)
            self.assertEqual(status, 200)
            self.assertEqual(result["digest"], expected.hex())
            self.assertEqual(result["request_id"], "r1")
            self.assertEqual(result["iterations"], 3)
            self.assertEqual(result["branch"], "mirror")
            self.assertEqual(result["instance"], "fixture-1")
            self.assertGreaterEqual(result["processing_ms"], 0)
            self.assertNotIn("payload", result)

    def test_validation_and_body_limit(self):
        good = {"request_id": "r", "payload": "x", "iterations": 1}
        invalid = [{}, [], {**good, "extra": 1}, {**good, "iterations": True},
                   {**good, "iterations": 0}, {**good, "iterations": 200001},
                   {**good, "iterations": 1.0}, {**good, "payload": ""},
                   {**good, "payload": "x" * 1025}, {**good, "payload": "\u00e9"},
                   {**good, "request_id": ""}, {**good, "request_id": "x" * 81},
                   b'{"request_id":"a","request_id":"b","payload":"x","iterations":1}',
                   b'not-json']
        for value in invalid:
            with self.subTest(value=str(value)[:80]):
                self.assertEqual(self.request(value)[0], 400)
        self.assertEqual(self.request(b"x" * 2049)[0], 413)
        self.assertEqual(self.request(good, path="/v1/actuate")[0], 404)
        self.assertEqual(self.request(good)[0], 200)

    def test_invalid_branch_fails_before_serving(self):
        for branch in ("", "shadow", "PRODUCTION", "admin"):
            with patch.dict(os.environ, {"CSC_PILOT_BRANCH": branch}):
                with self.assertRaises(ValueError):
                    PilotServer(("127.0.0.1", 0))

    def test_saturation_and_recovery(self):
        for _ in range(4):
            self.assertTrue(self.server.slots.acquire(blocking=False))
        request = {"request_id": "r", "payload": "x", "iterations": 1}
        try:
            self.assertEqual(self.request(request)[0], 503)
            self.assertEqual(self.request(method="GET", path="/healthz")[0], 200)
        finally:
            for _ in range(4):
                self.server.slots.release()
        self.assertEqual(self.request(request)[0], 200)


if __name__ == "__main__":
    unittest.main()
