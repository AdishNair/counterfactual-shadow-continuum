import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import threading
import unittest

from csc.cloud_pilot_coordinator import ACTIONS, run, validate_config


class FixtureHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        work = json.loads(body)
        self.server.received.append(work)
        if self.server.failure:
            self.send_response(503)
            self.end_headers()
            return
        digest = work["payload"].encode()
        for _ in range(work["iterations"]):
            digest = hashlib.sha256(digest).digest()
        result = {"request_id": work["request_id"], "iterations": work["iterations"],
                  "digest": "0" * 64 if self.server.mismatch else digest.hex(),
                  "branch": self.server.branch, "instance": "fixture-" + self.server.branch}
        payload = json.dumps(result).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


class CloudPilotCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.servers = {}
        self.threads = []
        self.endpoints = {}
        for branch in ACTIONS:
            server = ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler)
            server.branch, server.failure, server.mismatch, server.received = branch, False, False, []
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.servers[branch] = server
            self.threads.append(thread)
            self.endpoints[branch] = f"http://127.0.0.1:{server.server_port}/v1/work"

    def tearDown(self):
        for server in self.servers.values():
            server.shutdown()
            server.server_close()
        for thread in self.threads:
            thread.join()

    def test_equal_work_and_complete_jsonl(self):
        stream = io.StringIO()
        summary = run(self.endpoints, requests=2, iterations=3, stream=stream)
        records = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual(len(records), 9)
        self.assertEqual(summary["exit_code"], 0)
        for server in self.servers.values():
            self.assertEqual(server.received, self.servers["production"].received)
        for row in records[:-1]:
            self.assertTrue(row["identity_match"])
            self.assertTrue(row["digest_match"])
            self.assertEqual(row["replica_action"], ACTIONS[row["branch"]])
            self.assertGreaterEqual(row["latency_ms"], 0)
        self.assertEqual(records[-1]["kind"], "summary")

    def test_http_failure_is_local_and_does_not_change_exit(self):
        self.servers["mirror"].failure = True
        summary = run(self.endpoints, requests=2, iterations=1, stream=io.StringIO())
        self.assertEqual(summary["exit_code"], 0)
        self.assertEqual(summary["branches"]["mirror"]["errors"], 2)
        for branch in ("production", "alternative-low", "alternative-high"):
            self.assertEqual(summary["branches"][branch]["successes"], 2)

    def test_digest_mismatch_changes_exit_without_aborting(self):
        self.servers["alternative-low"].mismatch = True
        summary = run(self.endpoints, requests=2, iterations=1, stream=io.StringIO())
        self.assertEqual(summary["exit_code"], 1)
        self.assertEqual(summary["branches"]["alternative-low"]["digest_mismatches"], 2)
        self.assertEqual(summary["branches"]["production"]["successes"], 2)

    def test_invalid_endpoints_and_bounds(self):
        for endpoint in ("https://host/v1/work", "http://host/wrong", "http://u:p@host/v1/work",
                         "http://host/v1/work?q=x", "http://host/v1/work#x", "http://host /v1/work",
                         self.endpoints["mirror"]):
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                validate_config({**self.endpoints, "production": endpoint}, 1, 1, 1)
        for requests, iterations, timeout in ((0, 1, 1), (121, 1, 1), (1, 0, 1), (1, 200001, 1),
                                               (1, True, 1), (1, 1, 0.01), (1, 1, 11), (1, 1, float("nan"))):
            with self.assertRaises(ValueError):
                validate_config(self.endpoints, requests, iterations, timeout)
        self.assertTrue(all(not server.received for server in self.servers.values()))

    def test_output_failure_is_global(self):
        class BrokenStream:
            def write(self, value):
                raise BrokenPipeError()
        with self.assertRaises(BrokenPipeError):
            run(self.endpoints, requests=2, iterations=1, stream=BrokenStream())
        self.assertTrue(all(len(server.received) == 1 for server in self.servers.values()))


if __name__ == "__main__":
    unittest.main()
