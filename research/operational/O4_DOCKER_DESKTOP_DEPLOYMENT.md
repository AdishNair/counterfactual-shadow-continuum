# O4: Reproducible Docker Desktop Kubernetes deployment

Status: implementation task. The cluster is currently disabled; do not claim a deployment.

## Purpose
Create the smallest pinned Kubernetes deployment for the existing CPU-work
service and finite comparison coordinator. This is a controlled local testbed
on one physical host, not a public-cloud or operational deployment.

## Allowed files
- `deployments/cloud_pilot.yaml`
- `experiments/cloud_pilot_k8s.py`
- `tests/test_cloud_pilot_k8s.py`

Do not modify application code, historical Gate B manifests, Docker Desktop,
the cluster configuration, research conclusions, or `results/`.

## Frozen image
Use exactly:
`csc-cloud-pilot@sha256:89e730490850154832e4879f0b482f73f591fdf46fddb9d006b8a01944d35d1b`
with `imagePullPolicy: Never` in every container.

## Manifest contract
- Namespace `csc-cloud-pilot`; dedicated workload and coordinator service accounts;
  both disable service-account token automount.
- Four services/deployments on port 8090: production=2 replicas, mirror=2,
  alternative-low=1, alternative-high=3.
- Run `python -m csc.cloud_pilot`; set the matching `CSC_PILOT_BRANCH`.
- Coordinator is one finite Job running `python -m csc.cloud_pilot_coordinator`
  with 30 requests, 20000 iterations and 5-second per-request timeout.
- All containers: non-root UID/GID 10001, read-only root filesystem, no privilege
  escalation, drop all capabilities, RuntimeDefault seccomp, bounded CPU/memory.
- Production runs on `desktop-worker`; model branches on `desktop-worker2`;
  coordinator runs on `desktop-control-plane` with the required control-plane
  toleration. Placement is logical only because all nodes share one host.
- Default-deny ingress/egress. Branch pods accept TCP 8090 only from the
  coordinator. Coordinator may reach branch pods on 8090 and kube-dns on UDP/TCP 53.
- Job deadline 120 seconds, zero retries, never restart.

## Runner contract
- Standard library only. Subcommands: `check` and `run`.
- Require current context `docker-desktop`, exactly the three expected Ready
  nodes, the frozen image listed in every node runtime, and an absent pilot namespace.
- `check` is read-only and reports structured JSON.
- `run` applies the manifest, waits with finite timeouts, validates requested and
  runtime image identity, node placement and security context from live pod JSON,
  saves compact JSON/JSONL evidence incrementally in a new output directory,
  captures coordinator logs once, then deletes the namespace with a bounded wait.
- Cleanup failure is visible and makes the command nonzero. No retry, scaling,
  cluster reset, registry use, detached process or automatic repair.

## Acceptance
Run once: `python -m unittest tests.test_cloud_pilot_k8s -v`.
Mock subprocess calls; cover manifest invariants and refusal on wrong context,
node/image/pre-existing-namespace failure. Do not contact Kubernetes in tests.

## Report
DONE/BLOCKED/FAILED; files, exact test result, and remaining limitation.
