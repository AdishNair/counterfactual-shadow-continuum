# CSC current status handoff for Claude

**Status date:** 2026-12-02
**Purpose:** compact, shareable project state. This document separates completed
evidence from implementation work and incomplete experiments.

For a plain-language explanation of CSC, its intended contribution, and the
implemented scope, read `CLAUDE_CSC_CONTEXT_20261202.md` first.

## Bottom line

CSC has a materially better simulator-side predictor and a working remote
Kubernetes worker path. It does **not** yet have a validated real operational
cloud deployment, a completed new independent advisory study, or permission for
automatic policy promotion.

## Completed evidence

| Area | What completed | Evidence | Boundary |
|---|---|---|---|
| Predictor/ranking | Independent SUMO evaluation of the frozen regime-balanced lane predictor | `results/csc-regime-residual-evaluation-20261118-v2/` | 24 episodes, 72 windows, 72 production replays; regret reduction 0.549 vehicles/window versus original aggregate residual predictor, 95% paired regime-stratified bootstrap interval 0.264--0.853 |
| Advisory | Fixed gate issued 18 SUMO recommendations, one harmful | Same archive | Demonstrates neither safety nor a formal guarantee |
| Remote cloud execution | Three external Kubernetes worker Jobs completed with a pinned ARM64 image | `results/csc-faculty-403339c09a/` | Single self-managed Oracle Cloud k3s node; worker-only demonstration; the authoritative service remained local |
| Remote failure handling | One injected worker failure caused missing-evidence refusal | `results/csc-faculty-f0a0db8c5c/` | Two Jobs completed, one failed; comparison returned `ERROR`, no advice or actuation |
| Containment follow-up | A6/A7/A8/A12/A14 PASS; A13 INCONCLUSIVE; A13 PID NOT TESTED | `results/gateb-followup-20261111T094758Z-5d8f70e4/analysis-01/verified-results.json` | One bounded local deployment; no TLS, HA, whole-host containment, or PID result |

Both faculty archives have passed manifests and recorded SHA-256 hashes. The
remote normal run used a remote Kubernetes context and a digest-pinned image;
no credentials, public address, or token belongs in this handoff.

## Current implementation state

- `experiments/faculty_demo.py` supports explicit remote Kubernetes context and
  digest-pinned images. Remote mode rejects non-digest images before it creates
  remote objects and avoids local Docker export/exec.
- `deployments/Dockerfile.faculty` builds a non-root portable ARM64 worker image.
- `experiments/csc_risk_prospective.py` has frozen `seed_offset` and `timeout_s`
  fields so a successor can use fresh seeds without changing a prior freeze.
- Focused tests passed after these changes: `tests.test_faculty_demo` (15) and
  `tests.test_csc_risk_prospective` (7).

## What is not complete

1. The prospective advice successor is **not a result**. Its three December
   collections are incomplete: v1 stopped at 69/72 episodes with
   `independent resource/timeout stop`; v2 was interrupted after six episodes;
   v3 stopped at 70/72 with the same stop. Preserve these archives but do not
   analyse or combine them.
2. The cloud evidence is **not** a real operational deployment. It lacks a
   managed or multi-node cluster, actual user workload, scale/load/soak testing,
   remote authoritative service, and external enforcement testing.
3. The original full reliability certificate remains a historical comparator
   with zero useful held-out coverage. The old automatic-promotion and learning
   blocks still apply.
4. The original Gate B A1--A14 table remains frozen. The later follow-up must
   be cited separately; it cannot overwrite the original A6/A12/A13/A14 rows.

## Immediate next actions

1. Diagnose why prospective collection hits its wall-time condition although
   host memory remained above the safety floor. Check per-episode duration,
   worker cleanup, and timeout accounting. Do not retry the same frozen cohort.
2. If diagnosis supports it, define and freeze a fresh prospective protocol with
   a justified runtime budget, fresh seed offset, and unchanged safety floor.
3. For stronger cloud evidence, move the authoritative faculty service itself
   to a declared remote deployment, then run a predeclared bounded workload and
   failure study. Keep all alternatives non-actuating.
4. Do not make production-readiness, formal safety, real-traffic, or automatic
   policy-promotion claims from current evidence.

## Documentation rule

Result archives are immutable research evidence. Do not delete, overwrite, or
“clean up” files beneath `results/`. Historical markdown remains useful for
provenance; use this handoff and the leading updates in canonical documents for
the current state.
