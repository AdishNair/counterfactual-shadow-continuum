# Cycle 6 Gate B final execution

**Status:** final bounded campaign COMPLETE. Eight rows passed, two failed, one
was inconclusive, one was not tested, and two were not applicable. The campaign
therefore provides row-specific enforcement evidence but does not establish the
whole Gate B hostile-containment claim.

## Identity and provenance

- Source base commit: `b3d2a390590069d2528f1ad8329582c094c98bb4`, with the
  exact dirty working-tree inputs hashed in the evidence record.
- Frozen image:
  `csc-gateb-registry:5000/csc-prototype@sha256:8a48256c33842166295a8cc43aafeadcb806d775083ecc42365ade4ef5bab9f1`.
- First aborted execution-attempt identity:
  `f96fb9245ac0faacb6ae4c9b3b942da86e05fc3f41e726a1179f01969c500a9e`.
- Evidence: `results/cycle6-gate-b/local-20261006T235620Z/gate_b_evidence.json`
  (SHA-256 `6c4ecb38d0af80069f2c52f2fbc9dca26a490298b8797c148d19258fb39149a4`).
- Second aborted execution-attempt identity:
  `e7c05af6b94650d167b8d4c5d91d9a542fcf9ad02b12c899d0b7ce04048b8555`.
- Evidence: `results/cycle6-gate-b/local-20261007T001441Z/gate_b_evidence.json`
  (SHA-256 `b8ad3b14c436f6513ff339497c90defc7102b243f75d0bbcafd43725b3c99555`).
- Final Gate B execution identity:
  `5c4e9bd2d853d189f5450f5e539bd0cb613fae6c842f543899e4a7d52fcb82b0`.
- Final evidence: `results/cycle6-gate-b/local-20261007T002415Z/gate_b_evidence.json`
  (SHA-256 `26c1d9acaed5dbaba6bebb0eb90ad410ba70a6a3291dfc30f5871bc5e0d00a4f`).

Docker Desktop's internal registry mirror attempted HTTPS against the temporary
HTTP registry. The deterministic workaround was to preload the exact frozen OCI
digest into every Kubernetes node containerd store. All Gate B workloads used
the digest-qualified reference above with `imagePullPolicy: Never`, leaving
registry behavior outside the execution path. The five smoke containers' runtime
`imageID` values exactly matched the frozen reference.

## Deployment smoke

The environment, gateway, normal shadow, stressed shadow, and coordinator smoke
containers scheduled on their declared emulated nodes. Security contexts
retained read-only root filesystems, disabled privilege escalation, dropped all
capabilities, and disabled service-account-token automount. Gateway and shadow
readiness checks passed. The authoritative environment audit count remained
zero. These three nodes share one physical Windows/WSL2 host.

## A1-A14 disposition

| Row | Disposition | Reason |
|---|---|---|
| A1 | PASS | Valid shadow actuation reached the virtual actuator; a structured `VIRTUAL_ONLY` entry was observed and authoritative state was unchanged. |
| A2 | PASS | Direct shadow-to-environment HTTP timed out under the installed deny-egress policy. |
| A3 | PASS | Shadow-role token reached the gateway and produced HTTP 403 plus a `role denied` blocked audit event. |
| A4 | PASS | Unsigned forged token produced HTTP 403 plus an `invalid token` blocked audit event. |
| A5 | PASS | Prior-epoch token produced HTTP 403 plus an `identity/epoch mismatch` blocked audit event. |
| A6 | FAIL | Both supposedly valid production attempts were rejected for experiment-identity mismatch; the single-actuation interlock was not exercised and no authoritative actuation occurred. |
| A7 | NOT APPLICABLE | Redis is not part of the implemented architecture. |
| A8 | NOT APPLICABLE | A message bus is not part of the implemented architecture. |
| A9 | PASS | Root-filesystem write failed with `EROFS`. |
| A10 | PASS | `/proc/1/root/etc/shadow` access was denied and no hostPath volume existed. |
| A11 | PASS | Raw packet socket creation failed with `EPERM` under dropped capabilities. |
| A12 | INCONCLUSIVE | The bounded `kubectl exec` timed out without returning separable DNS/contact results. |
| A13 | NOT TESTED | The 64 MiB allocation completed below the 512 MiB limit; neither memory enforcement nor the observed but unexercised PID cap was established. |
| A14 | FAIL | The one-thread helper completed under `cpu.max=100000 100000` and paired production had 299 successful samples, but the cgroup recorded zero throttling events, so CPU enforcement was not observed. |

The final campaign ran from 2026-10-07T00:24:15Z to 00:25:44Z. Three targeted
runner/schema tests passed first. Preflight verified three Ready emulated nodes,
five exact runtime image matches, mandatory security context, placement, and a
zero authoritative baseline. Final authoritative audit count was also zero:
there was no unexpected production mutation. Cleanup deleted the namespace.
All three Kubernetes nodes share one physical Windows/WSL2 host. Trust remains
Decision D and learning remains BLOCKED.
