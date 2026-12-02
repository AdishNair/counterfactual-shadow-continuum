# O3: Finite in-cluster comparison coordinator

Status: implementation task. Do not deploy during this task.

## Purpose
Send the same finite request identities and CPU work to four isolated Kubernetes
services: production (2 replicas), mirror (2), alternative-low (1), and
alternative-high (3). Record observed outcomes without calling them factual
counterfactuals. The replica counts are the declared actions.

## Allowed files
- `csc/cloud_pilot_coordinator.py`
- `tests/test_cloud_pilot_coordinator.py`

Do not modify `csc/cloud_pilot.py`, Dockerfile, historical manifests, results or
research conclusions. Do not contact Kubernetes or external services.

## Contract
- CLI: `--requests` 1..120 (default 30), `--iterations` 1..200000 (default
  20000), `--timeout` 0.1..10 seconds (default 5), and four endpoint options.
- Endpoint defaults are the four Kubernetes service DNS names on port 8090.
- Accept only HTTP endpoints ending in `/v1/work`; reject credentials, queries,
  fragments, whitespace, and duplicate endpoint origins.
- For each request index, create one request_id and one deterministic ASCII
  payload. Submit the same JSON body to all four endpoints concurrently. No retry.
- Bound concurrency to four and response bytes to 4096. Disable redirects and
  ambient proxies. Do not save response bodies or raw exception text.
- Emit one JSON line per branch per request as soon as that request group
  completes. Fields: schema_version, request_id, branch, replica_action,
  started_at, ended_at, latency_ms, HTTP status/error class, instance, digest,
  returned iterations, and whether response identity/digest matched the group.
- Emit a final JSON summary line with per-branch request/success/error counts,
  latency median/p95, digest/identity mismatch counts and declared limitations.
- Any individual request failure is row-local. Invalid config or inability to
  write stdout is global failure. Exit nonzero if any identity/digest mismatch;
  HTTP failures remain measured outcomes and do not change exit code.
- Use standard library only. No Kubernetes API, scaling, actuation, credentials,
  persistence, detached process, or automatic retry.

## Acceptance
Run once: `python -m unittest tests.test_cloud_pilot_coordinator -v`.
Use four loopback fixture servers. Cover equal request identity/digest, one
endpoint HTTP failure that does not abort others, and invalid endpoints/bounds.
One directly related repair and one rerun are allowed. Do not run the full suite.

## Report
DONE/BLOCKED/FAILED; files, exact test result, and remaining limitation.
