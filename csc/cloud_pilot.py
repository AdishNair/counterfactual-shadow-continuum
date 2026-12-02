"""Bounded CPU-work fixture for the cloud pilot; no actuation API."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import threading
import time

MAX_BODY = 2048
MAX_RESPONSE = 4096
BRANCHES = {"production", "mirror", "alternative-low", "alternative-high"}


def validate_work(value):
    if not isinstance(value, dict) or set(value) != {"request_id", "payload", "iterations"}:
        raise ValueError("invalid fields")
    for field, limit in (("request_id", 80), ("payload", 1024)):
        text = value[field]
        if not isinstance(text, str) or not text or not text.isascii() or len(text) > limit:
            raise ValueError("invalid string")
    if type(value["iterations"]) is not int or not 1 <= value["iterations"] <= 200000:
        raise ValueError("invalid iterations")
    return value


def reject_duplicate_fields(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate field")
        value[key] = item
    return value


class PilotServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 8

    def __init__(self, address):
        self.branch = os.environ.get("CSC_PILOT_BRANCH", "")
        if self.branch not in BRANCHES:
            raise ValueError("CSC_PILOT_BRANCH must name a supported branch")
        self.instance = os.environ.get("HOSTNAME", "unknown")
        if len(self.instance) > 253:
            raise ValueError("HOSTNAME exceeds identity limit")
        self.slots = threading.BoundedSemaphore(4)
        super().__init__(address, PilotHandler)


class PilotHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def send_json(self, status, value):
        body = json.dumps(value, separators=(",", ":"), ensure_ascii=True).encode()
        if len(body) > MAX_RESPONSE:
            status, body = 500, b'{"error":"response size limit"}'
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/healthz":
            self.send_json(404, {"error": "unknown endpoint"})
            return
        self.send_json(200, {"status": "ready", "role": "CPU_WORKLOAD",
                             "branch": self.server.branch, "instance": self.server.instance})

    def do_POST(self):
        if self.path != "/v1/work":
            self.send_json(404, {"error": "unknown endpoint"})
            return
        if not self.server.slots.acquire(blocking=False):
            self.send_json(503, {"error": "work capacity exhausted"})
            return
        try:
            lengths = self.headers.get_all("Content-Length", [])
            if len(lengths) != 1 or "Transfer-Encoding" in self.headers:
                raise ValueError("invalid body framing")
            length = int(lengths[0])
            if length > MAX_BODY:
                self.send_json(413, {"error": "request size limit"})
                return
            if length <= 0:
                raise ValueError("empty body")
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError("incomplete body")
            work = validate_work(json.loads(raw, object_pairs_hook=reject_duplicate_fields))
            start = time.perf_counter()
            digest = work["payload"].encode("ascii")
            for _ in range(work["iterations"]):
                digest = hashlib.sha256(digest).digest()
            self.send_json(200, {"request_id": work["request_id"], "digest": digest.hex(),
                                 "iterations": work["iterations"],
                                 "processing_ms": (time.perf_counter() - start) * 1000,
                                 "branch": self.server.branch, "instance": self.server.instance})
        except (ValueError, TypeError, UnicodeError, TimeoutError):
            self.send_json(400, {"error": "invalid work request"})
        finally:
            self.server.slots.release()

    def log_message(self, *args):
        pass  # Payloads, request bodies and URL text are not persisted.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8090)
    args = parser.parse_args()
    with PilotServer((args.host, args.port)) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
