"""Bounded HTTP outcome capture. This is an observation scaffold, not CSC integration."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

MAX_BYTES = 64 * 1024


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def validate(url, samples, interval, timeout, environment):
    parsed = urlsplit(url)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or "?" in url or "#" in url or any(ord(c) < 33 for c in url)):
        raise ValueError("URL must be HTTP(S), without credentials, query, fragment or whitespace")
    _ = parsed.port  # Reject malformed ports before output creation.
    if not isinstance(samples, int) or not 1 <= samples <= 120:
        raise ValueError("samples must be an integer from 1 to 120")
    if not math.isfinite(interval) or not 0.1 <= interval <= 60:
        raise ValueError("interval must be from 0.1 to 60 seconds")
    if not math.isfinite(timeout) or not 0.1 <= timeout <= 10:
        raise ValueError("timeout must be from 0.1 to 10 seconds")
    if environment not in ("local", "operational"):
        raise ValueError("environment must be local or operational")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_once(url, timeout):
    """No redirects, ambient proxy, credentials, response text or exception messages."""
    status = None
    try:
        opener = build_opener(ProxyHandler({}), NoRedirect())
        try:
            response = opener.open(Request(url, method="GET"), timeout=timeout)
        except HTTPError as error:
            response = error
        with response:
            status = response.code
            body = response.read(MAX_BYTES + 1)
            truncated = len(body) > MAX_BYTES
            return {"http_status": status, "error": None,
                    "ok": 200 <= status < 300, "truncated": truncated,
                    "response_bytes": min(len(body), MAX_BYTES),
                    "body_sha256": None if truncated else hashlib.sha256(body).hexdigest()}
    except Exception as error:
        return {"http_status": status, "ok": False, "error": type(error).__name__,
                "truncated": None, "response_bytes": None, "body_sha256": None}


def sample(url, timeout):
    """A separate process bounds DNS, connect and slow-body reads together."""
    started = utc_now()
    clock = time.monotonic()
    try:
        child = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--worker", url, str(timeout)],
            capture_output=True, text=True, timeout=timeout, check=True,
        )
        result = json.loads(child.stdout)
    except subprocess.TimeoutExpired:
        result = {"http_status": None, "ok": False, "error": "SampleDeadlineExceeded",
                  "truncated": None, "response_bytes": None, "body_sha256": None}
    except (subprocess.CalledProcessError, ValueError):
        result = {"http_status": None, "ok": False, "error": "ObserverWorkerError",
                  "truncated": None, "response_bytes": None, "body_sha256": None}
    return {"started_at": started, "ended_at": utc_now(),
            "latency_ms": (time.monotonic() - clock) * 1000, **result}


def observe(url, samples, interval, timeout, output, environment="local"):
    validate(url, samples, interval, timeout, environment)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    started = utc_now()
    config = {"url": url, "samples": samples, "interval_seconds": interval,
              "timeout_seconds": timeout, "environment_declared": environment,
              "response_byte_cap": MAX_BYTES, "redirects": "disabled", "retries": 0}
    source_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with (output / "run.json").open("x", encoding="utf-8") as handle:
        json.dump({"started_at": started, "config": config, "source_sha256": source_hash}, handle, indent=2)
    completed = successes = 0
    state = "interrupted"
    try:
        with (output / "samples.jsonl").open("x", encoding="utf-8") as handle:
            for index in range(samples):
                record = {"sample": index, **sample(url, timeout)}
                handle.write(json.dumps(record, sort_keys=True) + "\n")
                handle.flush()
                completed += 1
                successes += int(record["ok"])
                if index + 1 < samples:
                    time.sleep(interval)
        state = "completed"
    finally:
        artifacts = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                     for path in (output / "run.json", output / "samples.jsonl") if path.exists()}
        manifest = {"schema_version": 1, "kind": "http_observation_scaffold",
                    "status": state, "started_at": started, "ended_at": utc_now(),
                    "config": config, "source_sha256": source_hash,
                    "completed_samples": completed, "successful_samples": successes,
                    "artifact_sha256": artifacts,
                    "limitations": ["Environment is operator-declared, not verified TRL evidence.",
                                    "No CSC branches or counterfactual validation are implemented.",
                                    "Latency includes observer process startup and response body read.",
                                    "One extra byte is read to detect truncation; response text is never stored."]}
        with (output / "manifest.json").open("x", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=2, sort_keys=True)
    return manifest


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--worker":
        url, timeout = sys.argv[2], float(sys.argv[3])
        validate(url, 1, 0.1, timeout, "local")
        print(json.dumps(request_once(url, timeout)))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--samples", type=int, default=10)
    parser.add_argument("--interval", type=float, default=1)
    parser.add_argument("--timeout", type=float, default=2)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--environment", choices=("local", "operational"), default="local")
    args = parser.parse_args()
    try:
        result = observe(**vars(args))
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))
    print(json.dumps({"output": str(args.output), "status": result["status"],
                      "completed_samples": result["completed_samples"],
                      "successful_samples": result["successful_samples"]}))


if __name__ == "__main__":
    main()
