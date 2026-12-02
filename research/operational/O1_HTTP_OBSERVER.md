# O1: Record actual HTTP outcomes

Status: implementation task. This is the first measurement component.

Allowed files: `experiments/cloud_observe.py`, `tests/test_cloud_observe.py`.
Use Python standard library. Do not alter CSC runtime behavior.

Build a CLI with --url, --samples (1..120), --interval (0.1..60 seconds),
--timeout (0.1..10 seconds), --output (new directory), and --environment
(local or operational, default local). Operational is an operator declaration,
not automatic validation of TRL.

Perform GET requests sequentially. Do not retry failures. Reject URL credentials,
query strings and fragments. Do not follow redirects to other hosts. Read at most
64 KiB plus one byte to detect truncation. Do not save response bodies or secrets.
Record status/error, UTC timestamps, monotonic latency, bytes, truncation and
SHA256 for complete bodies. Flush each JSONL observation immediately.
Write a final manifest containing config, source hash and artifact hashes.
Never reuse an output directory.

Acceptance: `python -m unittest tests.test_cloud_observe -v`.
Use a local HTTP fixture. Check successful and failed requests, bounds, and
overwrite refusal. Run once; one directly related repair/rerun is allowed.
Do not contact an external service without its explicit endpoint from the user.

Return: changed paths, test count/exit code, what is not yet integrated.
