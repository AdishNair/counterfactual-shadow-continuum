# O2: Bounded Kubernetes workload service

Status: implementation task. Environment: Docker Desktop Kubernetes, one physical host.

## Purpose
Create the smallest real HTTP workload whose outcome changes with available replicas.
This is a CPU work API used to evaluate replica-count decisions. It is not a document
system and it is not counterfactual evidence by itself.

## Allowed files
- `csc/cloud_pilot.py`
- `tests/test_cloud_pilot.py`
- `Dockerfile` only if the current default command cannot run the new module later

Do not modify historical Gate B source or manifests. Do not deploy during this task.

## Contract
- `GET /healthz` returns JSON status, role, branch and instance identity.
- `POST /v1/work` accepts JSON with exactly `request_id`, `payload`, `iterations`.
- `request_id`: nonempty ASCII string, maximum 80 bytes.
- `payload`: nonempty ASCII string, maximum 1024 bytes.
- `iterations`: integer 1..200000. Boolean is invalid.
- Request body maximum 2048 bytes. Reject missing/extra/invalid fields with 400 or 413.
- Perform deterministic repeated SHA256 work and return request_id, digest,
  iterations, processing_ms, branch and instance identity.
- Branch comes from `CSC_PILOT_BRANCH` and must be one of production, mirror,
  alternative-low, alternative-high. Start must fail for any other value.
- Instance identity comes from `HOSTNAME`; do not expose other environment values.
- Use `ThreadingHTTPServer`, bounded by a semaphore of 4 concurrent work requests.
  Return 503 when full. Set connection timeout and JSON response size explicitly.
- Do not persist payloads or request bodies. Do not expose an actuation/configuration API.
- CLI supports only host and port. Defaults: `0.0.0.0:8090`.

## Acceptance
One targeted command: `python -m unittest tests.test_cloud_pilot -v`.
Use an in-process server on loopback. Cover deterministic success, validation/body
limit, invalid branch startup, and saturation. Run once; one directly related
repair and one rerun are allowed. Do not run the full suite.

## Report
DONE/BLOCKED/FAILED; exact files; test count and exit code; remaining limitation.
