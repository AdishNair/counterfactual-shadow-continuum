# CSC research status

## Current update: external cloud evidence and incomplete prospective study (2026-12-02)

The current method-development implementation includes a lane-aware,
regime-balanced predictor and a remote-worker execution path. The independent
SUMO result below remains the strongest completed evidence for the improved
predictor. It is a simulator result, not physical traffic validation.

An external single-node Kubernetes demonstration completed on an Oracle Cloud
ARM VM. The current recorded normal archive,
`results/csc-faculty-cloud-normal-d163bff43b/`, places the two-replica
authoritative HTTP service and three non-authoritative branch Jobs on the
external node. Before/after production requests and 90/90 measured reference
requests succeeded. Kubernetes service port-forward selected one backend pod,
so the configured 1/2/3 observations do not establish scaling benefit. The
companion `results/csc-faculty-cloud-fault-15bde1363f/` records one injected
worker failure, comparison refusal, abstention, and preserved 2/2 authoritative
service continuity. This is bounded external implementation evidence, not a
managed multi-node deployment, operational customer workload, SLA, load/soak
result, cloud counterfactual validation, or production readiness.

A distinct frozen in-cluster replica-ranking trial subsequently removed the
host port-forward backend-selection artifact:
`results/csc-cloud-replica-ranking-1af311d5f7/`. The same ClusterIP workload
reached 1/2/3 backend instances at the respective configured counts and had no
request errors. Its predeclared measured cost-aware objective ranked one
replica best, while the existing queue model ranked three replicas best. This
single-run disagreement is negative evidence against using the current cloud
model to recommend replica actions; it is not a scaling or generalization
estimate. The cloud advisor remains uncalibrated and non-actuating.

Three frozen prospective-risk collections are retained as failed or partial
artifacts: `results/csc-risk-prospective-evaluation-20261202-v1/` stopped at
69/72 episodes, `...-v2/` was interrupted after six episodes, and `...-v3/`
stopped at 70/72 episodes. The v1 and v3 manifests record
`independent resource/timeout stop`. None may be analysed as an independent
advisory result. The failure is a protocol/runtime-cap issue to diagnose before
any separately frozen successor; it is not evidence for a reliability claim.

The original frozen Gate B table is unchanged. A separate follow-up archive
improved several previously unresolved enforcement observations: A6, A7, A8,
A12 and A14 PASS; A13 remains INCONCLUSIVE and its PID subtest was not run.
Those findings are follow-up evidence, not retroactive edits to the original
table. See `research/operational/CLAUDE_CURRENT_STATUS_20261202.md` for the
shareable current handoff.

## Independent SUMO ranking evaluation (2026-11-18)

The unchanged frozen regime-balanced lane predictor completed 24 independent
episodes and 72 windows, with 72 exact production replays. It reduced
top-action regret by 0.549 vehicles per window versus the original aggregate
residual predictor (95% paired, regime-stratified bootstrap interval 0.264 to
0.853). The fixed gate issued 18 recommendations, including one harmful
recommendation. These measurements apply to the declared SUMO experiment. The
temporal-transfer hypothesis remains unresolved. Decision D and the automatic
promotion block remain in force. [Methods and evidence](operational/CSC_METHOD_IMPROVEMENT.md)

## Final publication cycle (2026-11-13)

**Scientific outcome D: insufficient novelty/evidence for a new reliability
method or original general transfer characterization.** The broader temporal
transfer hypothesis remains INCONCLUSIVE; the completed certificate's positive
method claim remains NOT SUPPORTED. Decision D and blocked promotion remain.

- Novelty gate: PARTIALLY DISTINCT, targeted primary-source comparison in
  [CSC_ACTION_TRANSFER.md](operational/CSC_ACTION_TRANSFER.md). Broad factual/
  counterfactual validation failure and calibrated fallback already have precedents.
- Exploratory diagnosis complete: `results/action-transfer-diagnosis-20261113-v2/`.
  Conservative finite episode-max bounds dominate positive predicted advantages;
  comparison selectors inherit zero calibration coverage. No gate was retuned.
- Development gate passed: `results/factual-transfer-development-analysis-20261113-v1/`;
  eight fresh seeds, 24 windows, 480 model branches, 120 references, 24 factual
  replays. 751 artifacts verified. Its primary proxy is negative, not confirmation.
- The sole confirmation (`results/factual-transfer-final-evaluation-20261113-v1/`)
  safety-stopped after 717.151 s, at 2,118,463,488 available bytes, 29,020,160 below
  2 GiB. `results/factual-transfer-final-partial-verification-20261113-v1/` verified
  148/300 windows, 2,960 model branches, 740 references and 148 factual replays;
  152 windows remain uncollected. No partial held-out effects are estimated.
  Cleanup reported no errors; no study workers remained. Spec SHA-256:
  `0dbaf10ffe47742d07763afc507a5e6cdf9dd51624d52394a59e0070a70cc5d2`.
- Corrected-source sustained attempt: `results/csc-sustained-corrected-evaluation-20261113-v1/`,
  **BLOCKED before workload startup**, zero epochs. Available memory 2,330,169,344
  bytes; floor plus reserve 2,550,136,832 bytes; deficit 219,967,488. No original
  performance result is relabeled corrected-source performance.
- The canonical six-page IEEE draft reports completed-study negatives,
  exploratory diagnosis, development checks and both resource blockers. Generated
  assets: `results/factual-transfer-paper-export-20261113-v2/`. Reproduction map:
  `results/factual-transfer-reproducibility-20261113-v2/`. Eighteen focused checks
  pass, including real local workers, timing, differential sign and episode accounting.
  These software checks are not scientific confirmation. Final build: `results/factual-transfer-paper-build-20261113-v5/`;
  six-page rendered inspection: `results/factual-transfer-paper-inspection-20261113-v2/`.
  PDF SHA-256 `ffc13aecbdba13cb0f66847fc68c125fb444ad8f1ca1899442cac763dab15766`. Fifteen fonts embedded, no Type3 fonts,
  undefined references or overfull boxes; one harmless underfull paragraph warning.

No new scientific pivot, held-out tuning, further confirmatory retry or global
infrastructure change follows. The earlier campaign sections below are historical.
The necessary owner action is independent scientific/authorship review and a
track/venue decision using the verified shortlist in the paper's revision notes.

## Decision v2 action-transfer pivot (2026-11-12, main study complete)

The user-authorized retry after freeing host RAM completed successfully at
`results/action-transfer-evaluation-20261112-v3/`, using the unchanged frozen v2
source tree and a fresh output identity. All 80 episodes and 240 windows completed:
12 training, 20 calibration, 24 held-out test and 24 shift episodes. Collection
took 1,268.425 seconds; minimum available physical memory was 3,216,277,504 bytes,
above the unchanged 2-GiB floor. No safety threshold or model was changed.

Independent verification at `results/action-transfer-verification-20261112-v3/`
checked all 6,800 archive artifacts, 4,800 model branches, 1,200 reference rollouts
and 240 same-action replays without inconsistency. All 960 worker-pool cleanup
records report complete cleanup and zero errors; an OS query found no remaining
SUMO or CSC worker/collector processes. Raw manifest SHA-256:
`d18a5f42afc58f6130e5cfadf29f02b4c5df7fafa67ec8565e22b94db2c3caec`.

Frozen analysis completed at `results/action-transfer-analysis-20261112-v1/`;
all 37 analysis artifact hashes independently verified. **The proposed full
certificate failed its positive-method criterion:** it advised on 0/72 test
windows in every model setting, with zero net utility gain from keeping
production. Harm per advised decision is undefined, not evidence of safe advice.
Under shift it advised only in the larger shared-rate perturbation setting:
3/72 windows, one harmful recommendation. The other three settings still abstained
throughout. These are four paired model conditions on 24 independent episode
units per cohort, not 96 independent replications.

The pooled primary full-minus-calibration-selected-baseline contrast is
-0.032986 vehicles (paired whole-episode bootstrap 95% interval
[-0.084635, 0.000000]); this does not demonstrate benefit or equivalence. Exact
retrospective 50%-coverage ranking diagnostics favor the comparator by 0.842188
vehicles, but those rankings include negative-bound candidates and are not
executable certificate advice. They must not be reported as a certified online
50%-coverage result.

**Design limitation:** only 29/72 test windows and 32/72 shift windows had any
strictly beneficial alternative under the simulator reference. All other windows
had a strictly worse best alternative. The workload therefore could not support
50% strictly beneficial advice even with an oracle. This limits a broad negative
conclusion about action-transfer calibration. The named stronger perturbations
also reduced analytical test MAE relative to their smaller counterparts; their
names describe parameter magnitudes, not validated increasing error severity.
Learned predictors improve in-distribution MAE but degrade under the shifted
cohort. No retrospective tuning, new favorable regimes or held-out reruns follow.

**Research verdict: INCONCLUSIVE for the general hypothesis; positive method
claim NOT SUPPORTED for this frozen prototype.** Zero coverage and the oracle
headroom limitation prevent a useful selective-advice conclusion. Neither full
versus no-mirror ablations nor the placebo establish incremental prospective
mirror value at meaningful coverage. Decision D and blocked automatic promotion
remain. Manuscript/PDF, final demo and corrected-source sustained closure are
still pending; the sections below retain the engineering history and failed
attempt identities.

Next executable action: update the canonical manuscript to
report these negative results and design limitations without changing the
method against held-out data. The separately requested corrected-source
sustained measurement remains a technical-closure task.

### Implementation and earlier collection attempts

The latest user directive authorizes a new advisory-reliability campaign after
the previous campaign's final handoff. Its archives and verdict remain unchanged.
Current mechanism/prior-art/reference specification:
[CSC_ACTION_TRANSFER.md](operational/CSC_ACTION_TRANSFER.md). No new positive
certificate result, automatic promotion or trust upgrade is established.

G0 passed in `results/action-transfer-g0-20261112-v5/`: 60 actual SUMO rollouts,
five fixtures (two seeds, moderate/saturated and an added sigma=.2 case), five
distinct legal intervention choices, exact repeated/fresh-process same-action
reproduction, action-dependent insertion and authoritative-state preservation.
All 320 manifest-listed artifacts independently hash-verified. Earlier v1/v2/v3
gate failures and v4 memory-preflight failure are preserved. The reference
contract explicitly accounts for SUMO 1.28 native elapsed-clock and initial
pending-cache restoration limitations; no numeric comparison tolerance is used.

Implemented a domain-neutral, non-actuating episode-max calibrated-quantile
gate, strict advisory feature codec, timing/version/provenance/completeness
checks, normalized trained scales, and a projection from existing validated
BranchManager worker results. SUMO analytical estimates now use the existing
cold/warm worker entrypoint and only anchored past-rate forecasts. Targeted
checks pass, including real cold/warm processes, invalid/incomplete
evidence abstention, future-realization rejection and controlled transition
misspecification. These are software tests, not method-effectiveness evidence.
Implemented development-only action-aware residual prediction, error-scale
ablations, matched-information selectors, episode-max normalized calibration,
episode-bootstrap analysis and retrospective risk–coverage diagnostics. Analysis
tests verify current-reference blindness, episode counts, zero-contrast intervals
and end-to-end serialization using explicitly synthetic test fixtures. They are
not empirical method results. The complete regression gate at
`results/action-transfer-core-gate-20261112-v1/` ran 241 tests: 240 passed and
one unchanged cloud-HTTP body-limit test encountered Windows connection abort
10053. Its isolated diagnostic execution passed; the intermittent cause remains
unresolved. No clean complete-suite pass is claimed for this milestone.

Completed development pilot v2: six episodes, 18 windows, 360 actual model
branches and 90 SUMO reference interventions. Pilot v1's foreign-experiment
worker rejection is preserved; pools are correctly scoped, with no integrity
guard weakened. Pilot variance analysis is development-only at
`results/action-transfer-pilot-analysis-20261112-v1/`.

Main v1 stopped on memory after 12 training episodes. The resource correction
eliminates six idle workers and runs each episode in a fresh process. Its pilot
v3 completed six episodes, independently verified 583 artifacts, 360 model
branches, 90 reference rollouts and 18 same-action replays. Minimum available
memory was 2,766,569,472 bytes. Evidence:
`results/action-transfer-pilot-20261112-v3/` and
`results/action-transfer-pilot-verification-20261112-v1/`.

The resource-corrected main protocol is
`results/action-transfer-freeze-20261112-v2/frozen.json`, SHA-256
`3711e20765705cdb3f4c760b4b002bec4a18464ed03c80dab0e3ed173d4e5ffa`.
It fixes 12 training, 20 calibration, 24 test and 24 shift episodes, three windows
each. Collection `results/action-transfer-evaluation-20261112-v2/` safety-stopped
after 206.266 seconds: available physical memory 2,135,425,024 bytes, a deficit
of 12,058,624 below the unchanged 2-GiB floor. The startup reserve is an additional
384 MiB; neither threshold was lowered. Cleanup reported no errors, and an OS
process check found no remaining SUMO or CSC worker/collector processes.

Independent partial verification at
`results/action-transfer-partial-verification-20261112-v2/` checked all 1,347
artifacts and 45 completed windows: 36 training and nine calibration windows,
from 12 training and three calibration episodes. All 900 complete-window model
branches, 225 reference rollouts and 45 same-action replays were consistent.
The other 195 planned windows remain uncollected; **zero held-out test or shift
episodes completed**. The archive is PARTIAL NOT CONFIRMATORY. Heavy execution
stopped in that session; the subsequent user-authorized v3 retry is reported
above. Partial outcomes were not
used to tune models, select thresholds or assert certificate superiority.

**Disposition before the completed retry: INCONCLUSIVE.** G0 passes; advisory/certificate
mechanisms are implemented and locally tested; prospective reliability,
matched-coverage benefit and scientific novelty are not established. The paper
and compiled PDF still describe the prior campaign. Pivot-specific manuscript,
final demonstration and corrected-source sustained measurement remain incomplete;
the old 80.15% sustained result is not corrected-source performance. Decision D,
production-only authority and blocked automatic learning/promotion remain.

The blocked session's next action was to complete the frozen held-out collection in an environment
with a stable memory margin, using an unused output identity. Execute from the
freeze's copied `source/` tree, since live research documents now differ from
that immutable source closure. Recheck readiness first. Do not reuse v1/v2 result
identities, lower safety thresholds or interpret either partial archive as a
completed campaign. The old Claude handoff describes only the prior campaign.

## Final feasible cross-domain campaign (2026-11-12)

**Architectural verdict: INCONCLUSIVE.** All feasible collection, analysis and
manuscript work in the resumed campaign is complete. Decision D and blocked
learning/policy promotion remain. See
[CSC_SCIENTIFIC_DECISION.md](operational/CSC_SCIENTIFIC_DECISION.md) for methods,
source boundaries, exact evidence locations, negative findings and limitations.

V2 is unchanged and was not collected; pre-collection decision fixtures showed
its FIFO/mirror-first/EDF comparison did not discriminate. V3 freezes alternative-first
submissions and a varying-deadline cell (spec SHA-256
`89f9b89f9cb7bbb18733296c310f5f7b46bd1c92dac63153446fdac677ddb5d9`).
The 324-run local J1/cloud queueing study completed 9,720 production epochs and
18,821 source-aware branch replays without trajectory mismatch or observed
unauthorized mutation. Whole-set admission gained 24.67/23.33 percentage points
over FIFO in the partial-capacity traffic/cloud cells; it is a conventional
comparator, not established CSC novelty. Mirror-first had no consistent benefit.
Use exact-count contrasts at `results/csc-architecture-exact-20261112-v1/`:
the cloud-normal lower endpoint is exactly zero, not the floating-point 1.85e-17
in the retained first report. Raw: `results/csc-architecture-evaluation-20261112-v3/`.

Independent sustained seed 94729 completed 10,000 epochs with 7,614/9,500 (80.15%)
post-warmup complete sets, 2,377 dropped and 275 failed speculative branches;
37,348 reported traces replayed without mismatch. Late RSS/Python slopes remain
positive (+218.30/+3.661 bytes/epoch). Bounds on three workers/twelve tasks/43,164
serialized bytes do not establish bounded process memory. Raw and verification:
`results/csc-sustained-evaluation-20261112-v1/`, `results/csc-sustained-replay-20261112-v1/`.
The old Cycle 6 identity remains CLOSED NOT TESTED.

Separate Docker probes verified a 64-MiB memory cap (workload OOM exit 137,
oom_kill 0→1) and 16-PID cap (14 children, EAGAIN, hit count 0→2) with an external
surviving observer. Both disposable containers were removed. Evidence:
`results/csc-quota-evaluation-20261112-v1/`. This does not replace the earlier
Kubernetes inconclusive memory/PID dispositions or establish hostile containment.

Post-collection source review reproduced worker-reservation double counting.
A targeted accounting correction preserves cleanup/closure semantics; 41 affected
checks and the complete 223-execution gate pass at
`results/csc-postcollection-gate-20261112-v1/`. No corrected-source performance
measurement is claimed. Generic archived RuntimeError flags cannot attribute
every sustained failure. Measured source copies remain immutable; reproduce
performance from the v3 snapshot, not corrected current code.

The existing canonical IEEE manuscript is updated and compiled: 11 pages,
embedded fonts, no Type 3 fonts, unresolved references or overfull boxes, with
substantive rendered-PDF inspection. Final build:
`results/csc-paper-build-20261112-v2/`; final PDF SHA-256
`479dbf40e98a4dab8d1994f47a46b27487ee59ef4721684daf874e38d1be7094`.
No submission, publication readiness, physical cloud scaling, prospective trust,
multi-host validation or TRL upgrade is established. The final independent-review
handoff closes the campaign; no subsequent experiments are authorized by this
closure itself.

## Interim seam/mirror state before collection (2026-11-12)

A versioned first-party seam executes J1 traffic and a cloud replica queueing
test world through the same async coordinator, BranchManager, worker/reset
lifecycle, ledger, comparison, gateway and store. Cloud actions select 1/2/3
replicas with a declared scaling transient and finite queue. This is locally
tested software-world transfer, not physical cloud deployment or counterfactual
validity. The older O4 HTTP coordinator and O5 SUMO harness remain separate.
Cloud synchronous execution is unsupported. See `docs/DOMAIN_INTERFACE.md`.

`results/csc-core-gate-20261111-v1/` records 201 passing tests in 79.439 s;
runtime/test hashes still match. Two additional campaign analysis tests passed,
including original denominators under missing evidence and worker drain cost.
The current frozen local design is
`results/csc-architecture-freeze-20261112-v2/frozen.json`, SHA-256
`7e7f562241b9900ebd08ae025793b1febd35198c4d9dc71b0268735e429f439f`.
V1 is retained but superseded before collection to include test fixtures/package
sources. No evaluation identity was attempted or replaced. The preflight at
`results/csc-resource-preflight-20261112-v1/preflight.json` found 1,825,751,040
available host-memory bytes, below the unchanged 2 GiB margin. Docker allocation
and container limits do not replace this Windows host-memory check. No unrelated
process, container or configuration was changed.

Historical exploratory mirror results are in
`results/csc-mirror-posthoc-20261111-v1/`; exact analysis bytes are hash-verified
in `results/csc-mirror-source-20261111-v1/`. Across 144 policy-indexed windows
and six seed clusters, Pearson/Spearman associations are 0.563/0.450 for alternative
MAE, 0.078/0.133 for ranking failure, and 0.168/0.148 for simulation-derived regret.
Descriptive whole-seed bootstrap intervals for ranking/regret Spearman cross zero.
A context-preserving seed shuffle reaches at least the observed MAE association
in 24.7% of 720 permutations. These same-window post-hoc diagnostics establish
neither incremental prospective mirror value nor its absence. Decision D and
blocked learning/promotion remain. No architectural superiority is claimed.

Matched collection, prospective reliability, physical cloud decisions, sustained
memory, resource-enforcement closure, final scientific verdict, manuscript update
and Claude handoff remain incomplete. The final handoff is intentionally absent.
Continue from the frozen design only when host capacity is safe; do not reuse
historical experimental identities or alter frozen protocols.

**Status:** Canonical current research state including Cycle 7 O4 and O5
independent SUMO evaluation (2026-11-11). Earlier cycle evidence remains unchanged.

## Cycle 7 O5: independent simulator evaluation

Publication audit (requested O6, 2026-11-11): the canonical IEEE manuscript now
compiles to `research/cycle7/paper/main.pdf` (10 US Letter pages). Source-pinned
regeneration and independent raw-trace checks confirm MAE 2.028750 versus
3.8408854167 vehicles and an unrounded 47.1801478% reduction. Action agreement
is 112/144 policy-indexed cases, equivalently 56/72 distinct action sets; the
paper now explicitly states this duplication and the shared network/host.
Persistence is a weak stationary-queue baseline, so this is not an architectural
accuracy gain. All fonts are embedded without Type 3 fonts; all pages were
visually inspected and 22 references resolve. Build/audit/package provenance is
under `results/o6-publication-20261111T140316-29ee0cef/`. This is a generic
identified manuscript, not an accepted or venue-ready submission. DSN requires
category/anonymity/author checks; ITSC 2027 prohibits substantive LLM-generated
manuscripts, a blocker for this AI-assisted draft. No conference is selected,
no submission/upload occurred, and author approval is not inferred. This
publication milestone does not complete the separate operational O6 field gate.

Implemented `csc/sumo_adapter.py` and the bounded `experiments/sumo_o5.py`
harness using the existing CSC anchors, gateway, fluid model and virtual
actuator. SUMO/TraCI 1.28.0 supplies independently implemented microscopic
dynamics. The versioned straight-intersection action contract includes yellow/
all-red transitions; shadow inputs contain only current queues and past-rate
forecasts. Only the trusted evaluator receives future routes and microstates.
This is a narrow traffic adapter, not a general plugin or a second domain.

Frozen protocol: `research/cycle7/o5/frozen-protocol.json`, SHA-256
`32b778e06444708eb6abcda9039a290b87fbba2e318bafaf221c2ee0af2662d1`.
Raw evaluation: `results/o5-sumo-evaluation-20261111T132947-f9fb82ac/`.
Checked analysis: `results/o5-sumo-analysis-20261111T134030-32c9aaf7/`
(the exact analysis root is also recorded in `research/cycle7/o5/paper-export.json`).
Six independent seed units, six scenarios, two horizons, two production policies
and six evidence modes produced 864 completed executions; no cells failed or
were excluded, and 144 paired windows had identical production traces across
modes. Development failures and an invalid false-green smoke remain preserved
in `research/cycle7/o5/development-disposition.json`; none is confirmatory data.

Alternative queue MAE: calibrated fluid **2.029** versus persistence **3.841**
vehicles, **47.18%** lower. Paired whole-seed bootstrap 95% interval on absolute
reduction: **1.088–2.647 vehicles**. RQ1 met its frozen 20%-plus-positive-interval
criterion within this simulator cohort. Action agreement was **77.78%** and
simulation-derived regret **0.235 vehicles**. Mirror error was **2.343 vehicles**.
The restricted-approach 20-s cell favored persistence (1.617 vs 1.793); hidden
demand-change error rose to 5.522 vehicles at 40 s. Async did not lower mean
commit latency in this short threaded workload. All conditions and uncertainty
are retained; this is not universal fidelity or a scheduling-speedup claim.

Validation: nine focused adapter/analysis tests passed; ten existing core
regression tests passed; real smoke verified control readback, collision-free
operation and exact full-reload trajectories. Paper tables and figures derive
from the immutable archive in the existing `research/cycle7/paper/` manuscript.
Only simulation-based reference validity is extended. Physical causal validity,
prospective trust, hostile containment, general-domain transfer, operational
readiness and TRL 7 remain unestablished. **Decision D and blocked learning/policy
promotion remain unchanged.** O4 remains the completed single-host deployment
milestone and was not rerun.

## What we know

| Topic | Current evidence | Current conclusion |
|---|---|---|
| Authoritative boundary | Application gateway, identity, and replay tests; local fault studies | Production is authoritative only in the declared Junction J1 software environment. Local application checks do not establish hostile containment. |
| Replay and determinism | Immutable Cycle 6 Gate A archive; 69 completed archived replays | 65,207 first-party branch replays had zero mismatches within declared local checks. This is not physical validity. |
| Async coordination | Cycle 4 and Cycle 5 local async implementations and finite experiments | Production does not await shadow completion in the tested async loop. Logical decoupling does not establish resource non-interference or real-time safety. |
| Cold versus warm evidence | Immutable Cycle 5 86-run archive | Warm workers materially improved complete evidence in normal local cells; cold K=1/K=2 was zero. Delay pressure reduced median complete yield to zero. |
| Warm reset correctness | Current-code v1-v5 gates, final v5: 108 tests | Tested reset, hydration, recycle, replacement, contamination, malformed/stale/duplicate assignment cases pass for the declared deterministic first-party model. |
| Retained state and memory | Cycle 5 finite long probes | Named hot counts were capped; positive all-online RSS/Python slopes prevent a bounded-process-memory or plateau claim. |
| Storage and recovery | Cycle 6 15-run optional-store fault study | Tested optional-store faults preserved all 200 production epochs/run; sustained unavailability exhausted bounded spool and durable complete evidence fell to zero. No whole-disk, exactly-once, or recovery claim. |
| Production cadence and resources | Cycle 6 69-run short archive | Paired hashes/replay verified; executor high-water was 12 tasks/43,268 payload bytes with no admission rejections. Worst cadence was 61.757 ms, so robust cadence and resource non-interference are not established. |
| Trust | Frozen Cycle 4 source-isolated study and timing audit | **Decision D.** Alternative counterfactual trust is not established for policy use; current-window signals are post-window. |
| Learning | No learner; explicit runtime block | **BLOCKED.** No learning or policy-promotion claim is supported. |
| Domain transfer | O5 adds an independently implemented SUMO traffic environment | General-domain transfer remains unestablished; state/action/metric semantics remain traffic-specific. |
| Gate B deployment containment | Final digest-pinned Kubernetes campaign `5c4e9bd2...` | A1-A5 and A9-A11 PASS; A6/A14 FAIL; A12 INCONCLUSIVE; A13 NOT TESTED; A7/A8 N/A. No unexpected authoritative mutation. This is partial row-specific containment evidence, not a complete hostile-containment claim. |

## What remains unknown

- Whether useful evidence can be sustained under delayed work; Cycle 6 yielded 0.22% complete K=2 at 120 ms and 0% at 400 ms.
- Physical executor queue counts/bytes, cancellation retention, and production-path fault containment under sustained failure.
- Whether process memory reaches a stable bounded region during a sufficiently declared continuous run; Cycle 6's 10,000-epoch condition is CLOSED NOT TESTED after safety preflight.
- Storage availability, partial-write recovery, and an explicit separation of required production persistence from optional evidence persistence.
- Robust cadence tails under controlled load and the operating region where useful evidence and production health coexist.
- Hostile containment, physical traffic validity, domain independence, and cloud/K3s deployment behavior.

## Blocked or explicitly deferred

- **Trust:** remains Decision D. Do not generate Cycle 4 final held-out trust seeds or retune the failed selector.
- **Learning:** remains BLOCKED. Do not implement policy learning or policy promotion.
- **Deployment claims:** no resource isolation, real-time guarantee, hostile-container isolation, physical validity, or cloud validation claim is supported.

## Cycle 6 Gate A closure

The final Gate A archive identity is
`0f54874839f58ed2ecdea80ce94a9f585c61ff5bbeebd53787e5f77dac89bb82`
at Git commit `b3d2a39`. It scheduled and attempted 70 identities: 69 short
runs completed and one continuous identity was pre-flight blocked before a
production epoch at 1,812,451,328 available-memory bytes (<2 GiB). The raw
launcher status is `FAILED`; scientific accounting is **PRE-FLIGHT BLOCKED / NOT
TESTED**, not a performance failure. Under the frozen no-reuse rule it is CLOSED
NOT TESTED. See `research/cycle6/` and generated tables.

Trust remains **Decision D** and learning remains **BLOCKED**. Cycle 6 does not
establish counterfactual validity, long-run >=90% evidence, a memory plateau,
indefinitely bounded memory, hostile containment, or production readiness.

## Cycle 6 Gate B disposition

### Separately versioned authorization/resource follow-up (2026-11-11)

The original outcomes below remain immutable. A new source-frozen deployment at
`results/gateb-followup-20261111T094758Z-5d8f70e4/` exercised actual Redis 7.4.2
assignment ACLs and NATS 2.10.26 result subjects. Final derived dispositions are
in `analysis-01/verified-results.json`: **A6/A7/A8/A12/A14 PASS; A13 INCONCLUSIVE,
PID NOT TESTED**. Seven focused checks passed; no historical campaign was rerun.

Valid authenticated requests reached the existing interlock: one sequential and
one concurrent success in separate epochs, eight duplicate denials. Redis denied
eight protected/cross-branch operations, and NATS recorded nine subject permission
violations. Two model estimates were admitted; twelve invalid/replayed results
were rejected. Credentials were separated and excluded from recorded outputs.
DNS succeeded; prohibited off-namespace/public TCP contacts timed out with
reachable coordinator controls. CPU quota was 25000/100000; eight seconds of
pressure used 0.251 cores and recorded 80 throttled periods. Thirty normal and
thirty pressure plan commits succeeded; their 62-plan complete gateway audit
matched the expected action sequence. This is plan/audit integrity, not evolving
traffic dynamics or resource non-interference.

The first memory observer exited 137. A separate bounded probe recorded a
128-MiB pod as OOMKilled, but lost its observer/counters; its frozen success
criterion was not met. No unsafe attempt to exhaust the 9,294-PID cap was made.
The original automatic summary's A13 NOT TESTED fallback is superseded only by
this separate derived INCONCLUSIVE disposition; the original file is unchanged.
All three disposable namespaces were removed. Authenticated transports lack TLS;
restart/HA/durable exactly-once and whole-host containment remain unestablished.
Decision D and blocked learning/policy promotion remain.

The canonical paper now separates the original and follow-up tables, describes
the real Redis/NATS path, and reports resource/authorization observations and
negative memory results. A focused installed Humanize editorial pass retained
all measurements and AI attribution. Build and editorial provenance are in the
same evidence root; author/venue approval remains a submission gate.

### Original frozen campaign

Docker Desktop 4.94.0 / Kubernetes v1.36.1 provided three Ready emulated nodes
on one physical host. Its internal registry mirror attempted HTTPS against the
temporary HTTP registry. The exact frozen image was therefore preloaded into all
three node containerd stores, and Gate B used the digest-qualified image with
`imagePullPolicy: Never`. The non-evidentiary deployment smoke passed for five
containers, all runtime imageIDs matched, and the authoritative audit count
remained zero.

Aborted identities `f96fb924...` (malformed A1 branch fields) and `e7c05af6...`
(pre-A1 runner reference error) remain provenance only. After three targeted
tests passed, final execution identity
`5c4e9bd2d853d189f5450f5e539bd0cb613fae6c842f543899e4a7d52fcb82b0`
completed all rows once. A1-A5 and A9-A11 PASS; A6 and A14 FAIL; A12 is
INCONCLUSIVE; A13 is NOT TESTED; A7/A8 are NOT APPLICABLE. A6 never reached the
interlock because both tokens failed experiment-identity binding. A12 returned
no separable DNS/contact result before the bounded host timeout. A13 triggered
neither its 512 MiB memory limit nor an independently exercised PID limit. A14
showed `cpu.max=100000 100000` and uninterrupted paired production but zero
cgroup throttling events. Authoritative audit count remained zero and cleanup
succeeded. Gate B as a whole and hostile containment remain not established.
Trust remains Decision D; learning remains BLOCKED.

The 86-run archive remains immutable and is the only source for Cycle 5 performance numbers. Later v1-v5 gates validate current-code correctness paths only; they do not revise archive measurements.
