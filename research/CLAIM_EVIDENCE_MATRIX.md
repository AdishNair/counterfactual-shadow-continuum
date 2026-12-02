# Final publication claim update (2026-11-13)

## Current evidence addendum (2026-12-02)

| Claim | Current status | Evidence and boundary |
|---|---|---|
| External authoritative service and worker execution | DEPLOYMENT-VALIDATED, BOUNDED | `results/csc-faculty-cloud-normal-d163bff43b/`: pinned two-replica authoritative service, three isolated branch Jobs, valid before/after requests, 90/90 measured reference requests, and verified archive hashes on one OCI ARM node; one backend received the port-forwarded reference traffic |
| Missing-worker failure containment | DEPLOYMENT-VALIDATED, BOUNDED | `results/csc-faculty-cloud-fault-15bde1363f/`: injected worker failure caused comparison refusal and abstention while the same authoritative Deployment UID remained 2/2 Ready and served before/after requests |
| Real-cloud scaling or operational deployment | NOT ESTABLISHED | Single self-managed node; service port-forward selected one backend; no operational workload, multi-node scaling, soak/load study, managed control plane, SLA, or external policy-enforcement study |
| Cloud replica-ranking validity for the declared measured objective | NEGATIVE BOUNDED OBSERVATION | `results/csc-cloud-replica-ranking-1af311d5f7/`: an in-cluster ClusterIP workload reached all configured backends with 0 errors, but model best action `replicas-3` differed from measured cost-aware best `replicas-1`; one sequential trial is not a population estimate |
| Prospective successor gate | NOT MEASURED | `csc-risk-prospective-evaluation-20261202-v1`, `-v2`, and `-v3` are incomplete; no effects, coverage, or harm statistics are valid |

The original Gate B A1--A14 archive remains immutable. The later follow-up
adds evidence rather than changing that frozen table: A6/A7/A8/A12/A14 PASS,
A13 INCONCLUSIVE, and A13 PID NOT TESTED in
`results/gateb-followup-20261111T094758Z-5d8f70e4/analysis-01/verified-results.json`.

| Claim | Current status | Evidence and boundary |
|---|---|---|
| A new superior reliability method | NOT SUPPORTED | Completed certificate study has zero test advice; no positive-method criterion met |
| Original general factual-to-alternative failure law | NOT ESTABLISHED | Closest prior art overlaps; temporal empirical question is PARTIALLY DISTINCT |
| Frozen zero-coverage explanation | EXPLORATORY | `results/action-transfer-diagnosis-20261113-v2/`; finite bounds, inherited comparator threshold, imperfect predictions and limited beneficial opportunities |
| Temporal incremental mirror value | INCONCLUSIVE | Final attempt verified 148/300 windows but safety-stopped; no partial test effects used |
| New error factors | DEVELOPMENT-VALIDATED ONLY | Eight independent development episodes, source-bound SUMO forks; no held-out characterization |
| Corrected-source sustained performance | NOT MEASURED | `results/csc-sustained-corrected-evaluation-20261113-v1/`: reserve preflight blocked, zero epochs |
| Publication readiness | NOT ESTABLISHED | Empirical/artifact draft compiled; author approval, venue fit, template/anonymity, costs/attendance and public artifact decisions remain |

The historical matrix below retains prior source-specific evidence. A beneficial
opportunity count limits strictly beneficial advice, not total advice coverage.
No field deployment, physical validity, formal safety or promotion claim is upgraded.

# CSC evidence-to-claim matrix

**Status:** Includes the resource-blocked Decision v2 advisory pivot and the
completed feasible cross-domain campaign, 2026-11-12,
alongside source-scoped Cycle 4/5/6/7 evidence. This matrix distinguishes
local software evidence from deployment or physical validation. Historical
evidence remains immutable; reviewed Cycle 4 findings are scoped below.

| Claim | Status | Evidence | Confidence | Limitation | What would upgrade it |
|---|---|---|---|---|---|
| Simulator intervention reference replay | G0 PASS, VERSION-SCOPED | `results/action-transfer-g0-20261112-v5/`: 60 SUMO rollouts, five legal choices, exact repeated/fresh-process comparison; all 320 artifact hashes verified | Bounded engineering gate | Explicit static clock/pending-cache protocol; not analytical-mirror accuracy or physical counterfactual truth | Broader reference validation under separately defined dynamics |
| Action-transfer advisory/certificate implementation | IMPLEMENTED AND LOCALLY TESTED | `csc/advice.py`; strict feature/timing/provenance gates; existing real cold/warm workers; development pilot and analysis tests | First-party prototype only | Labeled simulator calibration; no automatic actuation, causal identification or arbitrary-shift guarantee | Complete held-out assessment |
| Certificate or mirror improves selective advice | POSITIVE METHOD CLAIM NOT SUPPORTED; GENERAL HYPOTHESIS INCONCLUSIVE | Complete `results/action-transfer-evaluation-20261112-v3/`; `results/action-transfer-analysis-20261112-v1/`; independent verification | 24 test and 24 shift episode units; conditions paired within episodes | Full certificate advises 0/72 test windows in every setting; oracle beneficial alternatives only 29/72; no demonstrated incremental mirror value at useful coverage | This study cannot justify a benefit claim or general disproof; retain the negative result and design limitations without test-set tuning |
| Distinctive CSC architectural benefit | INCONCLUSIVE | 324 matched runs at `results/csc-architecture-evaluation-20261112-v3/`; exact contrasts `results/csc-architecture-exact-20261112-v1/` | Six local seed units | Whole-set admission is conventional; no consistent mirror-first gain; no independent novelty proof | Independent adversarial review and a demonstrably distinctive mechanism |
| Shared execution across J1/cloud queueing | MEASURED LOCALLY | Same coordinator/worker/ledger/gateway; 9,720 production epochs, 18,821 replayed traces, zero mismatches or observed unauthorized mutations | Bounded first-party transfer | Two queueing-related software worlds, mixed traffic hooks; no physical cloud scaling/development-cost comparator | Broader independent validation |
| Sustained complete evidence and memory plateau | NOT ESTABLISHED | New 10,000-epoch run: 80.15% measured completeness, 275 failures; late RSS/Python +218.30/+3.661 B/epoch | One finite run | Reservation correction tested only after collection; no corrected-source long run | Separate authorized sustained validation; historical failures stay unchanged |
| Tight Docker memory/PID quotas bind | OBSERVED IN BOUNDED PROBES | `results/csc-quota-evaluation-20261112-v1/`; memory 64 MiB/OOM kill; PID 16/EAGAIN | Actual cgroup events with external observer | Not Kubernetes or hostile-code validation; supervisor stayed alive | No broader enforcement claim inferred |
| Prospective mirror information | NOT ESTABLISHED | `results/csc-mirror-posthoc-20261111-v1/` and source reconstruction | Post-hoc diagnostics only | Context-preserving shuffle comparable; no prospective held-out labels | Independently justified timing/holdout protocol |
| Branches start from equivalent captured state | ESTABLISHED LOCALLY | `tests/test_core.py`; historical matrix replay | Moderate within validated schema | Capture excludes external unmodeled state | Versioned adapter and deployed capture validation |
| Same supplied inputs are replayed | ESTABLISHED LOCALLY | `experiments/replay.py`; `results/matrix/replay-verification.json` | High for recorded local traces | Supplied exogenous futures are not generally known online | Live-input synchronization and availability study |
| Shadows cannot actuate at application boundary | ESTABLISHED LOCALLY | Gateway/identity tests in `tests/test_core.py` and `tests/test_failures.py` | Moderate | Cooperative local software; no hostile OS containment | Policy-enforcing adversarial deployment tests |
| Shadow failures preserve logical production trajectory | ESTABLISHED LOCALLY | Cycle 4 162 runs; paired seed production/workload hashes and replay | Moderate within tested configuration | Selected faults; malformed numeric guard subsequently fixed outside archive | Longer independent fault campaign and storage interruption |
| Async production does not await shadow completion | ESTABLISHED LOCALLY | `csc/pending.py`; next-epoch test; `red_team_cycle4_review.md` | Moderate/high within finite cooperative loop | Post-loop shutdown joins; coordinator storage/comparison still costs time | Continuous run with bounded history and independently timed path |
| Local cadence under slow shadows | PARTIALLY SUPPORTED | Five seed-pairs per condition; `tables/cycle4_async_tables.md` | Moderate descriptive local | No equivalence margin; mostly dropped/expired evidence; 40 ms pacing | Useful evidence yield and controlled contention at declared load |
| Mirror reproduces production uniformly | NOT ESTABLISHED | Confirmatory factorial and Cycle 3 failure analysis | Moderate for bounded rejection | Model mismatch and horizon dependence | New justified calibrated model with fresh validation |
| Alternative counterfactual trust | NOT ESTABLISHED | Decision D; `research/evidence/cycle1/reference_fidelity_analysis.md` | Moderate for failed tested gate | Authored-software outcomes, not physical futures | Independently validated useful prospective reliability |
| Divergence/horizon selector usefulness | NOT ESTABLISHED | Cycle 4 calibration: no qualifying rule; final not generated | Moderate for gate rejection; none for held-out utility | Structural abstention conflict, shuffled control comparable, epsilon post-window | New causal-timing question, independent splits and useful prospective validation |
| K overhead and scaling | PRELIMINARY | `results/matrix/REPORT.md` | Low beyond that host | K limited to two distinct alternatives; spawned workers | Larger randomized warmed-worker scaling study |
| Hostile containment | PARTIALLY SUPPORTED; NOT ESTABLISHED AS A WHOLE | Original Gate B table retained unchanged; separate follow-up `results/gateb-followup-20261111T094758Z-5d8f70e4/analysis-01/verified-results.json`: A6/A7/A8/A12/A14 PASS | Runtime interlock, Redis ACL, NATS subject/result admission, tested network paths and CPU quota | A13 INCONCLUSIVE, PID NOT TESTED; no TLS, restart/HA or whole-host containment; one physical host | Resolve remaining resource/containment boundaries under separate protocols |
| Physical validity | NOT ESTABLISHED | Authored J1 and independent SUMO simulation only | None | No physical observations | External calibrated measurement and independent validation |
| Domain independence | LIMITED FIRST-PARTY LOCAL TRANSFER TESTED; GENERALITY NOT ESTABLISHED | `csc/domains.py`, `csc/cloud_domain.py`, `tests/test_domains.py`; `results/csc-core-gate-20261111-v1/gate.json` | Local J1/cloud queueing correctness | Shared async worker/lifecycle/gateway/ledger; no comparative campaign, physical cloud decisions or development-cost comparator | Frozen comparative collection and domain/deployment replication |
| Learning benefit | BLOCKED | `learning_enabled` rejected; RQ4 Decision D | None | No learner or policy-outcome experiment | Explicit future authorization and independently passed trust gate |
| Warm reset/equivalence | LOCALLY TESTED FOR DECLARED FIRST-PARTY MODEL | `research/evidence/cycle5/warm_worker_correctness.md`; final v2 66-test gate | Moderate within first-party deterministic contracts | Explicit guards plus finite contamination tests; invalid-return reuse and transport/queue lifecycle concerns require separate review | Extend reset/schema/lifecycle gate for changed models/transports |
| Warm improves complete evidence yield | SUPPORTED IN TESTED NORMAL CELLS | `research/evidence/cycle5/cycle5_results_analysis.md`; 86 verified runs | Moderate for paired local observation | Cold K1/K2 zero; warm K1 1.000/K2 median .994; delay medians zero; three units and uncontrolled host | Fresh longer operating-region replication under controlled host load |
| Hot ledger/ring retained counts are bounded | OBSERVED IN FINITE LONG PROBES | `research/evidence/cycle5/runtime_retention_design.md`; 3,000/1,000-epoch tables | Moderate for measured structures | Physical executor queue unmeasured; counts do not prove RSS plateau or indefinite memory bounds | Physical queue accounting and longer memory-allocation diagnosis |
| Continuous memory reaches stable plateau | NOT ESTABLISHED | All-online trend supplement, `research/evidence/cycle5/cycle5_results_analysis.md` | Positive late slopes observed | RSS +339.915/+265.009 bytes per epoch; Python +23.340/+191.497 bytes per epoch; finite duration | Diagnose allocations and validate stable trends in fresh longer runs |
| Production cadence robust across tested runs | NOT ESTABLISHED | Full paired per-seed timing/pressure tables | Moderate descriptive evidence | Many group medians near 40ms but severe individual timing degradation; no equivalence margin | Controlled longer cadence/tail study retaining every run |
| Shared-resource non-interference | NOT ESTABLISHED | Measured limited CPU/memory/storage pressure plus actual timing degradation | None for isolation; descriptive interference observed | One uncontrolled Windows host; stress intensity differs; causes not isolated | Verified controlled resource scheduling and stronger safe pressure |
| Graceful evidence-only degradation | PARTIALLY SUPPORTED FOR BOUNDED ADMISSION; NOT UNIVERSAL | Requested/admitted/completed K and fault tables | Moderate for fixed admission | Delay conditions reduce median admitted/completed K to zero and lose mirrors; storage fault aborts production | Deadline-aware capacity/storage contract and direct queue measures |
| Total archive storage is bounded | NOT ESTABLISHED | Append-only evidence design | None | Archive grows with epochs; no quota/export service | Declared quota/export preserving immutable research |
| Worker/delivery faults preserve trajectory | LOCALLY TESTED WITH QUALIFIERS | `research/evidence/cycle5/cycle5_failure_recovery.md`; final 12-case campaign | Moderate for tested local faults | Physical cases preserve trajectory; synthetic cases establish ledger behavior; cadence guarantee absent | Sustained failure/recovery and durable delivery study |
| Storage faults affect only evidence | REFUTED FOR TESTED IMPLEMENTATION | Transient CFR error aborts after 1/12 planned production epochs | High for injected local path | No failover; persistent errors can prevent failure manifest update | Separate production durability from bounded speculative persistence |
| Domain interface is implemented | VERSIONED FIRST-PARTY SEAM LOCALLY TESTED | `docs/DOMAIN_INTERFACE.md`; 201-test gate and two analysis tests | Bounded software implementation | Cloud async only; realized replay; general plugin and operational transfer unestablished | Matched studies and controlled cloud deployment |
| Same-window epsilon is pre-decision | NOT ESTABLISHED; CURRENT COMPUTATION POST-WINDOW | `research/evidence/cycle5/information_timing_audit.md`; `csc/compare.py` | High for current dependency timing | Current comparison needs outcomes; historical signals require declared age/cutoff | Separate prospective causal-timing trust protocol |

No systems success upgrades a counterfactual-validity claim, and no trust result
establishes resource isolation. Unsupported claims are research gaps, not hidden
positive results.

## Cycle 7 O4 controlled deployment (2026-11-11)

| Claim | Status | Evidence | Limitation |
|---|---|---|---|
| Frozen pilot services execute in Kubernetes with traceable inputs, identities and cleanup | CONTROLLED DEPLOYMENT-VALIDATED | `results/o4-prerequisites-20261111T123223-abdc904b/attempt-02/summary.json`; `derived-v2/o4-verification.json` under that evidence root; 120/120 requests, nine pinned-image pods, namespace removed | One finite CPU-work comparison on three logical nodes sharing one physical host; failed attempt 01 preserved; no causal replica-performance, traffic-domain validity, O6 or TRL 7 claim |
| Bounded pilot TCP isolation and container constraints | OBSERVED FOR TESTED PATH / CONFIGURATION | Same root: `attempt-02-observations/observer-isolation-security.json`, `observer-policies.json`, `live-policy-rules.json`; permitted coordinator work succeeded while mirror-to-production health timed out | Only the tested TCP path; security process/cgroup observations sampled one mirror, configurations checked on nine pods; no controller-crash, hostile-bypass or destructive resource-limit test |

Decision D, counterfactual-trust restrictions and learning/policy-promotion blocks
remain unchanged. Operational demonstration, external validation and TRL 7 are
not established by O4. Raw and derived artifacts retain exact source hashes and
the failed-attempt disposition; later success does not replace earlier evidence.

## Cycle 7 O5 independent simulator boundary (2026-11-11)

O6 publication audit: pinned regeneration and independent reconstruction confirm
the exact 47.1801478% reduction. The 77.78% ranking result is 56/72 distinct
action sets (112/144 policy labels), not 144 independent ranking trials. Six
seed clusters share one network/simulator/host, and the persistence baseline
ignores forecasts/calibration; no CSC architecture-induced accuracy improvement
is established. The 10-page compiled IEEE manuscript and scientific/visual/build
checks are indexed by `results/o6-publication-20261111T140316-29ee0cef/`.
Generic formatting completion is not conference acceptance or venue readiness;
AI/authorship, target/category, anonymity and venue policies remain author gates.
Decision D and learning/promotion blocks are unchanged.

| Claim | Status | Evidence | Limitation |
|---|---|---|---|
| SUMO adapter and forecast-only comparison | IMPLEMENTED, LOCALLY TESTED AND SIMULATOR-EVALUATED | `csc/sumo_adapter.py`; `experiments/sumo_o5.py`; 9 adapter tests, 10 core regression checks; frozen protocol `research/cycle7/o5/frozen-protocol.json` | Specialized straight-intersection contract; not a general domain API or hostile-code sandbox |
| Calibrated fluid beats persistence on predefined alternative queue MAE | SUPPORTED WITHIN FROZEN SUMO COHORT | `results/o5-sumo-evaluation-20261111T132947-f9fb82ac/`; checked analysis indexed by `research/cycle7/o5/paper-export.json`; 2.029 vs 3.841 vehicles, 47.18% reduction; paired bootstrap reduction interval 1.088–2.647 | Six seed clusters; not every condition; persistence wins the 20-s restriction cell; no physical causal interpretation |
| Best-action prediction and mirror validity | PARTIAL, SIMULATION-REFERENCED | Same evidence: 77.78% best-action agreement, 0.235-vehicle simulation-derived regret, 2.343-vehicle mirror MAE | Imperfect ranking; mirror error is post-window; no predictive uncertainty model or prospective trust gate |
| Evidence-mode production invariance | OBSERVED FOR FROZEN ONE-WINDOW EXPERIMENT | 864 complete mode executions, 144 paired windows, zero trace mismatches or exclusions | Dedicated local thread harness; not a new legacy process-executor, closed-loop performance or resource-isolation validation |
| Independent simulator implies physical truth, trusted promotion or TRL 7 | NOT ESTABLISHED / BLOCKED | No physical or policy-learning experiment; Decision D retained | SUMO references share scenario/simulator assumptions; physical calibration and separately authorized trust gates are required |

All historical runs and failed/invalid development attempts remain unchanged.
The existing IEEE manuscript incorporates these results with complete condition
tables, negative findings, seed-level intervals and primary-source references.

## Cycle 5 final closure boundary

**A. Immutable measured archive.** All timing, evidence-yield, resource, replay, and failure claims in this matrix come solely from the 86-run archive at `results/cycle5-async/local-20261006-v1/`, collected with source identity `9e473658ebd91e004e9caa9bb02971e95db98e22b76771bc45b7e9dd783b4cba`.

**B. Defects discovered after collection.** The original read-only review retained R1-R7 for that source: storage can abort production; transport/queue/reuse paths needed correction; memory did not plateau; cadence was heterogeneous; and delayed conditions collapsed yield. These are not retroactively erased.

**C. Later current-code gates.** Successive v1-v5 gates repaired narrowly scoped source paths. The final v5 gate passed 108 tests in 28.362 seconds at `results/cycle5-validation/post-review-hardening-20261006-v5/` (full identity `c3e81bb6c4148f9b899970b5e71fe8a8b77226ba862ff3b7d1fd0f767cdda4be`). Its independent judgment found no CRITICAL, MAJOR, or MODERATE issue in that bounded scope; one MINOR integration-coverage limitation remains. These are current-code correctness tests, not new performance evidence.

**D. Closure classification.** No CRITICAL finding invalidates a Cycle 5 measured conclusion. No MAJOR implementation defect prevents this v5 tree from serving as the starting source for a separately preregistered Cycle 6 study. R1/R5/R6/R7 and the physical-queue/durability questions remain MODERATE empirical limitations for future measurement; they cannot support production, memory, storage, or resource-independence claims. The v5 integration-coverage gap is MINOR and documented only.

The matrix therefore treats archive-supported results and current-code-only properties separately. Trust remains Decision D and learning remains BLOCKED.

## Cycle 6 Gate A closure boundary

Cycle 6 short-run systems evidence comes only from
`results/cycle6-gate-a/local-20261007-v3/`, final archive identity
`0f54874839f58ed2ecdea80ce94a9f585c61ff5bbeebd53787e5f77dac89bb82`,
Git commit `b3d2a39`. It is distinct from Cycle 5's measured source, the
post-Cycle-5 v5 correctness-only source, and precollection correction closures.
Verification/replay passed for 69 completed runs. The continuous identity is
PRE-FLIGHT BLOCKED / NOT TESTED (raw launcher `FAILED`, zero production epochs),
not an executed long-run result.

| Cycle 6 claim | Status | Evidence | Limitation |
|---|---|---|---|
| Archive replay and trajectory preservation | SUPPORTED | `research/cycle6/tables/gate_a_verification_replay.json` | Declared local replay scope only |
| Short-run normal/CPU/memory/storage warm-K=2 evidence | SUPPORTED | `research/cycle6/tables/gate_a_synthesis.json` | Three units, finite local pressure |
| Delayed evidence sustainability | NOT SUPPORTED | 120 ms 0.22%; 400 ms 0% complete K=2 | Tested delays only |
| Mirror-first one-slot reduction | SUPPORTED | 0 complete K, about 96% mirror retention | Fixed capacity condition only |
| Optional evidence-store isolation | SUPPORTED | All tested fault runs retained production; sustained fault loses durable evidence | Not disk tolerance/once semantics |
| Uniform/real-time cadence | NOT SUPPORTED | Worst interval 61.757 ms | No hard-real-time claim |
| 10,000-epoch >=90% criterion and memory plateau | NOT TESTED | Continuous identity blocked before production | Closed under frozen no-reuse rule |
| Hostile containment / production readiness | PARTIALLY SUPPORTED / NOT SUPPORTED | Final Gate B `5c4e9bd2...` completed: 8 PASS, 2 FAIL, 1 INCONCLUSIVE, 1 NOT TESTED, 2 N/A | Bounded local enforcement only; incomplete registry and one physical host |
