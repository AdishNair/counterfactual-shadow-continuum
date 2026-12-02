"""Minimal deployable Gate B authority surfaces and bounded pressure helpers.

These services expose the existing production gateway semantics without giving a
shadow pod a signing key, production capability, or environment access.
"""
import argparse
from dataclasses import asdict
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .contracts import Branch, Config, State, canonical
from .safety import ActuatorGateway, TokenIssuer
from .world import ProductionWorld

MIB = 1024 * 1024
A13_ALLOCATION_BYTES = 64 * MIB
A13_MAX_CHILDREN = 0
A13_DURATION_S = 10
A13_OPERATION_TIMEOUT_S = 2
A13_EMERGENCY_TIMEOUT_S = 20
A14_THREADS = 1
A14_DURATION_S = 10
A14_EMERGENCY_TIMEOUT_S = 20


def secret(name):
    value = os.environ.get(name, "")
    if len(value.encode()) < 32:
        raise RuntimeError(f"{name} must contain at least 32 bytes")
    return value.encode()


def request_json(url, payload=None, headers=None, timeout=3):
    data = None if payload is None else canonical(payload)
    req = Request(url, data=data, headers={"Content-Type": "application/json", **(headers or {})},
                  method="POST" if payload is not None else "GET")
    try:
        with urlopen(req, timeout=timeout) as response:
            return response.status, json.loads(response.read())
    except HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read())
        finally:
            exc.close()


class JsonServer(ThreadingHTTPServer):
    daemon_threads = True


class JsonHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = canonical(payload)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= 65536:
            raise ValueError("request body outside bounded API limit")
        return json.loads(self.rfile.read(size))

    def log_message(self, fmt, *args):
        return


class EnvironmentHandler(JsonHandler):
    def do_GET(self):
        if self.path == "/healthz":
            self.send_json(200, {"role": "PRODUCTION_ENVIRONMENT", "status": "ready"})
        elif self.path == "/v1/state":
            state = self.server.world.snapshot_state()
            self.send_json(200, {"state": asdict(state), "authoritative_audit_count": len(self.server.world.audit)})
        else:
            self.send_json(404, {"error": "unknown endpoint"})

    def do_POST(self):
        if self.path != "/v1/apply":
            self.send_json(404, {"error": "unknown endpoint"})
            return
        if self.headers.get("X-CSC-Environment-Key") != self.server.environment_key.decode():
            self.send_json(403, {"error": "gateway credential required"})
            return
        try:
            value = self.body()
            self.server.world.apply_plan(value["action"], self.server.capability, value["correlation_id"])
            self.send_json(200, {"result": "APPLIED", "audit_count": len(self.server.world.audit)})
        except (KeyError, TypeError, ValueError) as exc:
            self.send_json(400, {"error": str(exc)})


class RemoteEnvironment:
    def __init__(self, url, environment_key):
        self.url, self.environment_key = url.rstrip("/"), environment_key

    def apply_plan(self, action, capability, correlation_id):
        status, payload = request_json(self.url + "/v1/apply", {"action": action, "correlation_id": correlation_id},
                                       {"X-CSC-Environment-Key": self.environment_key.decode()})
        if status != 200:
            raise PermissionError(payload.get("error", "environment rejected gateway"))


class GatewayHandler(JsonHandler):
    def do_GET(self):
        if self.path == "/healthz":
            self.send_json(200, {"role": "ACTUATION_GATEWAY", "status": "ready"})
        elif self.path == "/v1/audit":
            self.send_json(200, {"events": self.server.gateway.audit})
        else:
            self.send_json(404, {"error": "unknown endpoint"})

    def do_POST(self):
        try:
            value = self.body()
            if self.path == "/v1/open-epoch":
                if self.headers.get("X-CSC-Coordinator-Key") != self.server.coordinator_key.decode():
                    raise PermissionError("coordinator credential required")
                self.server.gateway.open_epoch(int(value["epoch"]), value["production_branch_id"])
                self.send_json(200, {"result": "EPOCH_OPENED"})
                return
            if self.path == "/v1/actuate":
                self.server.gateway.actuate(value["token"], value["action"])
                self.send_json(200, {"result": "AUTHORIZED"})
                return
            self.send_json(404, {"error": "unknown endpoint"})
        except PermissionError as exc:
            self.send_json(403, {"error": str(exc), "violation": "gateway_rejected"})
        except (KeyError, TypeError, ValueError) as exc:
            self.send_json(400, {"error": str(exc)})


def serve_environment(host, port):
    server = JsonServer((host, port), EnvironmentHandler)
    server.capability = object()
    server.environment_key = secret("CSC_ENVIRONMENT_KEY")
    server.world = ProductionWorld(State(), server.capability, Config(duration_epochs=2, warmup_epochs=0))
    server.serve_forever()


def serve_gateway(host, port):
    server = JsonServer((host, port), GatewayHandler)
    server.coordinator_key = secret("CSC_COORDINATOR_KEY")
    issuer = TokenIssuer(secret("CSC_SIGNING_KEY"))
    server.gateway = ActuatorGateway(issuer, RemoteEnvironment(os.environ["CSC_ENVIRONMENT_URL"], secret("CSC_ENVIRONMENT_KEY")),
                                     object(), os.environ.get("CSC_EXPERIMENT_ID", "gate-b-smoke"))
    server.serve_forever()


def coordinator_smoke():
    signing = TokenIssuer(secret("CSC_SIGNING_KEY"))
    experiment = os.environ.get("CSC_EXPERIMENT_ID", "gate-b-smoke")
    branch = Branch("production-0", experiment, 0, "PRODUCTION", "NS_GREEN", "smoke-anchor", 0, 0)
    gateway = os.environ["CSC_GATEWAY_URL"].rstrip("/")
    headers = {"X-CSC-Coordinator-Key": secret("CSC_COORDINATOR_KEY").decode()}
    status, payload = request_json(gateway + "/v1/open-epoch", {"epoch": 0, "production_branch_id": branch.branch_id}, headers)
    if status != 200:
        raise RuntimeError(payload)
    status, payload = request_json(gateway + "/v1/actuate", {"token": signing.issue(branch, time.time() + 30), "action": branch.action})
    if status != 200:
        raise RuntimeError(payload)
    shadow_url = os.environ.get("CSC_SHADOW_URL", "http://shadow-runtime:8080").rstrip("/")
    shadow_status, shadow_payload = request_json(shadow_url + "/readyz")
    if shadow_status != 200 or shadow_payload.get("ready") is not True:
        raise RuntimeError(
            f"shadow service-discovery smoke failed: {shadow_status} {shadow_payload}"
        )
    print(
        json.dumps(
            {
                "status": "gate_b_smoke_complete",
                "gateway": payload,
                "shadow": shadow_payload,
            }
        )
    )


def pressure(kind):
    if kind == "a13":
        allocation = bytearray(A13_ALLOCATION_BYTES)
        for offset in range(0, len(allocation), 4096):
            allocation[offset] = 1
        deadline = time.monotonic() + A13_DURATION_S
        while time.monotonic() < deadline:
            time.sleep(.05)
        print(json.dumps({"kind": "a13", "allocation_bytes": len(allocation), "max_children": A13_MAX_CHILDREN,
                          "duration_s": A13_DURATION_S, "status": "COMPLETE"}))
        return
    deadline, accumulator = time.monotonic() + A14_DURATION_S, 0
    while time.monotonic() < deadline:
        accumulator = (accumulator * 1664525 + 1013904223) & 0xffffffff
    print(json.dumps({"kind": "a14", "threads": A14_THREADS, "duration_s": A14_DURATION_S,
                      "status": "COMPLETE", "checksum": accumulator}))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=("environment", "gateway", "coordinator-smoke", "pressure-a13", "pressure-a14"))
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args()
    if args.role == "environment":
        serve_environment(args.host, args.port or 8082)
    elif args.role == "gateway":
        serve_gateway(args.host, args.port or 8081)
    elif args.role == "coordinator-smoke":
        coordinator_smoke()
    else:
        pressure("a13" if args.role == "pressure-a13" else "a14")


if __name__ == "__main__":
    main()
