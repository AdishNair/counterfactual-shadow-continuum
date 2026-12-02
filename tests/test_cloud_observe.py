import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest

from experiments.cloud_observe import MAX_BYTES, observe, sample, validate


class Endpoint(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/slow":
            time.sleep(0.6)
        status = 503 if self.path == "/failure" else 302 if self.path == "/redirect" else 200
        self.send_response(status)
        if status == 302:
            self.send_header("Location", "http://localhost:1/never-follow")
        self.end_headers()
        try:
            self.wfile.write(b"x" * (MAX_BYTES + 8) if self.path == "/large" else b"healthy")
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def log_message(self, *args):
        pass


class CloudObserveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Endpoint)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_success_archive_hashes_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "fresh"
            result = observe(self.url, 2, 0.1, 2, output)
            records = [json.loads(line) for line in (output / "samples.jsonl").read_text().splitlines()]
            self.assertEqual(result["successful_samples"], 2)
            self.assertEqual(len(records), 2)
            self.assertEqual(records[0]["body_sha256"], hashlib.sha256(b"healthy").hexdigest())
            self.assertFalse(records[0]["truncated"])
            for name, digest in result["artifact_sha256"].items():
                self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), digest)
            original = (output / "manifest.json").read_bytes()
            with self.assertRaises(FileExistsError):
                observe(self.url, 1, 0.1, 2, output)
            self.assertEqual((output / "manifest.json").read_bytes(), original)

    def test_failure_and_redirect_are_observations(self):
        for path, status in (("/failure", 503), ("/redirect", 302)):
            result = sample(self.url + path, 2)
            self.assertEqual(result["http_status"], status)
            self.assertFalse(result["ok"])

    def test_response_cap_has_no_partial_hash(self):
        result = sample(self.url + "/large", 2)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["response_bytes"], MAX_BYTES)
        self.assertIsNone(result["body_sha256"])

    def test_deadline_bounds_worker(self):
        start = time.monotonic()
        result = sample(self.url + "/slow", 0.1)
        self.assertFalse(result["ok"])
        self.assertLess(time.monotonic() - start, 2)

    def test_bad_configuration_is_rejected(self):
        for url in ("file:///tmp/a", "http://user:pass@localhost/", self.url + "?key=secret", self.url + "#secret"):
            with self.assertRaises(ValueError):
                validate(url, 1, 0.1, 1, "local")
        for samples, interval, timeout in ((0, 1, 1), (121, 1, 1), (1, 0, 1), (1, 61, 1), (1, 1, 11), (1, float("nan"), 1)):
            with self.assertRaises(ValueError):
                validate(self.url, samples, interval, timeout, "local")


if __name__ == "__main__":
    unittest.main()
