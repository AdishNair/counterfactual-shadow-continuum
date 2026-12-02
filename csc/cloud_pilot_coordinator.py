"""Finite HTTP comparison runner. Replica actions are declarations, not verified state."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import http.client
import json
import math
import statistics
import sys
import time
from urllib.parse import urlsplit

from .cloud_pilot import MAX_RESPONSE, reject_duplicate_fields

ACTIONS = {"production": 2, "mirror": 2, "alternative-low": 1, "alternative-high": 3}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def validate_config(endpoints, requests, iterations, timeout):
    if set(endpoints) != set(ACTIONS):
        raise ValueError("exactly four branch endpoints are required")
    if type(requests) is not int or not 1 <= requests <= 120:
        raise ValueError("requests must be an integer from 1 to 120")
    if type(iterations) is not int or not 1 <= iterations <= 200000:
        raise ValueError("iterations must be an integer from 1 to 200000")
    if not math.isfinite(timeout) or not 0.1 <= timeout <= 10:
        raise ValueError("timeout must be from 0.1 to 10 seconds")
    origins = set()
    for endpoint in endpoints.values():
        parsed = urlsplit(endpoint)
        if (parsed.scheme != "http" or not parsed.hostname or parsed.path != "/v1/work"
                or parsed.username is not None or parsed.password is not None
                or "?" in endpoint or "#" in endpoint
                or any(ord(char) < 33 for char in endpoint)):
            raise ValueError("endpoint must be HTTP /v1/work without credentials, query or fragment")
        origin = (parsed.hostname.lower(), parsed.port or 80)
        if origin in origins:
            raise ValueError("branch endpoint origins must be distinct")
        origins.add(origin)


def submit(branch, endpoint, work, expected_digest, timeout):
    start = time.perf_counter()
    record = {"schema_version": 1, "kind": "request", "request_id": work["request_id"],
              "branch": branch, "replica_action": ACTIONS[branch], "started_at": utc_now(),
              "http_status": None, "error_class": None, "instance": None, "digest": None,
              "iterations": None, "identity_match": None, "digest_match": None, "success": False}
    parsed = urlsplit(endpoint)
    connection = http.client.HTTPConnection(parsed.hostname, parsed.port or 80, timeout=timeout)
    try:
        body = json.dumps(work, sort_keys=True, separators=(",", ":")).encode("ascii")
        connection.request("POST", parsed.path, body, {"Content-Type": "application/json"})
        response = connection.getresponse()
        record["http_status"] = response.status
        if not 200 <= response.status < 300:
            record["error_class"] = "HTTPStatusError"
            return record
        raw = response.read(MAX_RESPONSE)
        if not response.isclosed():
            record["error_class"] = "ResponseSizeLimit"
            record["identity_match"] = record["digest_match"] = False
            return record
        value = json.loads(raw, object_pairs_hook=reject_duplicate_fields)
        if not isinstance(value, dict):
            raise ValueError("invalid response")
        instance = value.get("instance")
        digest = value.get("digest")
        iterations = value.get("iterations")
        record["instance"] = instance if isinstance(instance, str) and 0 < len(instance) <= 253 else None
        record["digest"] = digest if isinstance(digest, str) and len(digest) == 64 and all(c in "0123456789abcdef" for c in digest) else None
        record["iterations"] = iterations if type(iterations) is int else None
        record["identity_match"] = (value.get("request_id") == work["request_id"]
                                    and value.get("branch") == branch
                                    and record["iterations"] == work["iterations"]
                                    and record["instance"] is not None)
        record["digest_match"] = record["digest"] == expected_digest
        record["success"] = record["identity_match"] and record["digest_match"]
        if not record["success"]:
            record["error_class"] = "ResponseMismatch"
    except (ValueError, UnicodeError) as error:
        record["error_class"] = type(error).__name__
        record["identity_match"] = record["digest_match"] = False
    except Exception as error:
        record["error_class"] = type(error).__name__
    finally:
        connection.close()
        record["ended_at"] = utc_now()
        record["latency_ms"] = (time.perf_counter() - start) * 1000
    return record


def run(endpoints, requests=30, iterations=20000, timeout=5, stream=None):
    validate_config(endpoints, requests, iterations, timeout)
    stream = sys.stdout if stream is None else stream
    records = {branch: [] for branch in ACTIONS}
    started = utc_now()

    def emit(value):
        stream.write(json.dumps(value, sort_keys=True, allow_nan=False) + "\n")
        stream.flush()

    with ThreadPoolExecutor(max_workers=4) as workers:
        for index in range(requests):
            work = {"request_id": f"cloud-{index:04d}", "payload": f"csc-cloud-workload-{index:04d}",
                    "iterations": iterations}
            expected = work["payload"].encode("ascii")
            for _ in range(iterations):
                expected = hashlib.sha256(expected).digest()
            futures = {branch: workers.submit(submit, branch, endpoints[branch], work, expected.hex(), timeout)
                       for branch in ACTIONS}
            group = [future.result() for future in futures.values()]
            for record in group:
                records[record["branch"]].append(record)
                emit(record)
    summary = {"schema_version": 1, "kind": "summary", "started_at": started, "ended_at": utc_now(),
               "config": {"requests": requests, "iterations": iterations, "timeout_seconds": timeout,
                          "endpoints": endpoints, "replica_actions_declared": ACTIONS}, "branches": {},
               "limitations": ["Controlled comparison outcomes are not factual production counterfactuals.",
                               "Replica counts are declared actions; this runner does not inspect Kubernetes.",
                               "Four requests run concurrently per group; groups are sequential.",
                               "Socket timeout is not a total DNS/request deadline.",
                               "Latency percentiles include HTTP failures and successful responses."]}
    mismatch = False
    for branch, rows in records.items():
        latencies = sorted(row["latency_ms"] for row in rows)
        identity_errors = sum(row["identity_match"] is False for row in rows)
        digest_errors = sum(row["digest_match"] is False for row in rows)
        success = sum(row["success"] for row in rows)
        summary["branches"][branch] = {"requests": len(rows), "successes": success,
                                        "errors": len(rows) - success,
                                        "latency_median_ms": statistics.median(latencies),
                                        "latency_p95_ms": latencies[math.ceil(0.95 * len(latencies)) - 1],
                                        "identity_mismatches": identity_errors, "digest_mismatches": digest_errors}
        mismatch |= bool(identity_errors or digest_errors)
    summary["exit_code"] = int(mismatch)
    emit(summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=int, default=30)
    parser.add_argument("--iterations", type=int, default=20000)
    parser.add_argument("--timeout", type=float, default=5)
    for branch in ACTIONS:
        parser.add_argument(f"--{branch}-url", default=f"http://csc-pilot-{branch}:8090/v1/work")
    args = parser.parse_args()
    endpoints = {branch: getattr(args, branch.replace("-", "_") + "_url") for branch in ACTIONS}
    try:
        summary = run(endpoints, args.requests, args.iterations, args.timeout)
    except ValueError as error:
        parser.error(str(error))
    except OSError:
        return 2
    return summary["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
