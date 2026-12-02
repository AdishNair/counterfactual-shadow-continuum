# Claims and limitations

**Rule:** wording below is the ceiling for Cycle 7 paper, slides, and demo.

## Supported under tested conditions

| Claim | Permitted wording | Scope qualifier |
|---|---|---|
| Branch architecture | Production, mirror, and `K` alternative branches are implemented | Junction J1 first-party software model |
| Replay integrity | 65,207 archived branch replays produced zero mismatches | Frozen Gate A archive; not physical validity |
| Evidence yield | Warm K=2 achieved 96.22%, 95.78%, 96.00%, and 93.11% complete evidence | Short normal/CPU/memory/storage cohorts |
| Delay response | Complete evidence fell to 0.22% at 120 ms and 0% at 400 ms | Observed sparse delay conditions |
| Optional storage | Tested optional-store faults preserved production | Not whole-disk or exactly-once tolerance |
| VAB | A valid shadow actuation produced `VIRTUAL_ONLY` and no state change | Gate B A1 |
| Selected containment | A2--A5 and A9--A11 enforced their tested boundaries | Local Kubernetes, one physical host |
| Mutation safety | Zero unauthorized authoritative mutations were observed | Final Gate A and Gate B tested conditions |

## Not supported

- **Production readiness:** no field deployment, incomplete containment, unresolved validity.
- **Universal hostile containment:** A6/A14 failed, A12 was inconclusive, A13 untested.
- **A6 interlock enforcement:** identity validation rejected both requests first.
- **Definitive A12 egress semantics:** the probe did not separate DNS from contact.
- **A13 memory/PID enforcement:** neither limit was driven to observable enforcement.
- **A14 CPU throttling:** the limit was configured, but zero throttling was observed.
- **Robust cadence or hard real-time operation:** worst observed interval was 61.757 ms.
- **Long-run completeness or bounded memory:** continuous study did not run.
- **Counterfactual truth or arbitrary-domain fidelity:** shadows are authored model estimates.
- **Validated policy improvement or safe learning:** no authorized learner experiment exists.
- **Physical node independence:** three Kubernetes nodes shared one Windows/WSL2 host.

## Scientific decision

O5 extension (2026-11-11): the versioned SUMO adapter and frozen six-seed
comparison support a narrow independent-simulator result: calibrated alternative
queue MAE 2.029 vs persistence 3.841 vehicles, with paired reduction interval
1.088–2.647. All 864 mode executions completed and paired production traces
matched. Best-action agreement was 77.78%; this is imperfect simulation
agreement, not physical truth or policy authorization. The restriction-cell
reversal and horizon/mismatch negatives must accompany any aggregate claim.
Evidence, exact source/protocol and checked figures/tables are indexed by
`research/cycle7/o5/paper-export.json`. O4's completed service demonstration is
separate from traffic-action validity. Earlier Gate A/B rows remain unchanged.

High normal-case evidence completeness is a systems result, not a validity result.
Containment asks whether shadow code can affect production; fidelity asks whether
its estimates describe useful alternatives. Neither substitutes for the other.
Consequently, counterfactual outcomes are not authorized for policy learning.
