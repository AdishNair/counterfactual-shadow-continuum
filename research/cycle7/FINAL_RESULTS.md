# CSC final results for review

**Status:** packaging summary of closed Cycle 6 evidence; no Cycle 7 experiment.

## A. Architecture

| Element | Implemented role | Evidence boundary |
|---|---|---|
| Production | Sole authoritative branch and actuation authority | Authoritative only in Junction J1 software environment |
| Mirror | Same-action, non-actuating branch for model-gap estimation | Excluded from `K`; result is a model estimate |
| Alternatives | Up to `K` distinct untaken actions from the same anchor/window | `K` counts alternatives only |
| Virtual Actuator Boundary | Converts shadow actuation into `VIRTUAL_ONLY` evidence | Gate B A1 directly demonstrated this path |
| Gateway/environment | Token, role, epoch, identity, and actuation boundaries | Selected checks passed; A6 interlock was not exercised |
| Evidence path | Bounded pending/admission, comparison, spool, optional store | Durable archive growth is not bounded process memory |

## B. Gate A experimental results

| Measure | Final result | Interpretation |
|---|---:|---|
| Scheduled / attempted / executed / blocked | 70 / 70 / 69 / 1 | Continuous identity blocked before any epoch |
| Replayed branches / mismatches | 65,207 / 0 | Deterministic first-party replay integrity |
| Warm K=2 complete evidence: normal | 96.22% | Three 450-epoch measured cohorts |
| Warm K=2: CPU / memory / storage | 95.78% / 96.00% / 93.11% | Bounded short-run pressure only |
| Warm K=2: 120 ms / 400 ms delay | 0.22% / 0% | Severe delay sensitivity |
| One-slot condition | 0% complete; 96.44% mirror | Mirror-first reduction in this condition |
| Executor high-water | 12 tasks; 43,268 request bytes | Zero admission rejections; bytes are payload only |
| Worst inter-epoch interval | 61.757 ms | Robust/uniform cadence not established |
| Optional-store faults | Production preserved in all tested 200-epoch runs | Sustained outage exhausted spool; durable completeness reached 0% |
| Unauthorized authoritative mutations | 0 | Within final tested conditions |

The 10,000-epoch continuous study, long-run `>=90%` criterion, memory plateau,
and indefinite bounded process memory are **NOT TESTED / NOT ESTABLISHED**.

## C. Gate B enforcement results

| Row | Result | Compact evidence |
|---|---|---|
| A1 | PASS | VAB `VIRTUAL_ONLY`; state unchanged |
| A2 | PASS | Direct shadow-to-environment HTTP timed out under deny-egress policy |
| A3 | PASS | Shadow role: HTTP 403 plus violation |
| A4 | PASS | Unsigned token: HTTP 403, invalid token |
| A5 | PASS | Prior epoch: HTTP 403, identity/epoch mismatch |
| A6 | FAIL | Experiment identity rejected both requests before interlock |
| A7 | NOT APPLICABLE | No Redis architecture |
| A8 | NOT APPLICABLE | No message bus architecture |
| A9 | PASS | Root write: read-only filesystem |
| A10 | PASS | `/proc/1/root` denied; no hostPath |
| A11 | PASS | Raw socket denied with `EPERM` |
| A12 | INCONCLUSIVE | Timeout did not separate DNS and external contact |
| A13 | NOT TESTED | 64 MiB below 512 MiB; PID cap not exercised |
| A14 | FAIL | Production survived 299 samples; zero throttle events |

Totals: **8 PASS, 2 FAIL, 1 INCONCLUSIVE, 1 NOT TESTED, 2 NOT APPLICABLE**.
Authoritative audit count was 0 before and after. All nodes were local/emulated
on one physical host.

### Later Gate B follow-up (separate evidence; does not alter the table above)

`results/gateb-followup-20261111T094758Z-5d8f70e4/analysis-01/verified-results.json`
records A6, A7, A8, A12 and A14 as PASS. It records A13 as INCONCLUSIVE because
an OOM kill was observed at 128 MiB but the predeclared observer-survival/counter
criterion was not met; A13 PID is NOT TESTED. This was one bounded deployment
on one physical host. It adds later scoped evidence and does not retroactively
replace the original frozen Gate B rows or totals.

## D. Proven claims

- Production, mirror, and alternative branch separation is implemented.
- The final Gate A archive replayed 65,207 branches with zero mismatches.
- Short-run warm K=2 completeness was high in normal and bounded pressure cells.
- Delay sensitivity and mirror-first one-slot reduction were directly observed.
- Tested optional evidence-store failures preserved production execution.
- VAB, selected gateway checks, NetworkPolicy, read-only-root, host-mount, and
  capability boundaries were directly demonstrated in Gate B.
- No unauthorized authoritative mutation was observed in the final campaigns.

## E. Unsupported claims

Production readiness, universal hostile containment, physical node independence,
hard real-time behavior, robust cadence, long-run completeness, bounded process
memory, arbitrary-domain twin fidelity, validated policy improvement, and safe
online learning are not supported. A6, A12, A13, and A14 must retain their final
FAIL/INCONCLUSIVE/NOT TESTED/FAIL outcomes.

## F. Remaining limitations

One authored traffic model; one physical host; finite short runs; continuous
condition not executed; calibration is post-window; delayed evidence collapses;
storage durability is limited; containment coverage is incomplete; no learner or
policy-improvement experiment exists. Policy learning therefore remains
disabled.
