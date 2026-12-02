# Results from this workspace

## Current evidence update (2026-12-02)

- **Completed external cloud worker demonstration:**
  `results/csc-faculty-403339c09a/` is a passed, hash-verified external
  single-node Kubernetes run. Three pinned-image remote worker Jobs completed;
  the comparison stayed advisory-only and the authoritative service was not
  remotely actuated.
- **Completed failure-path demonstration:**
  `results/csc-faculty-f0a0db8c5c/` is a passed, hash-verified injected worker
  failure. The comparison returned an error for missing evidence rather than
  producing advice.
- **Not a completed advisory study:** prospective-risk runs
  `csc-risk-prospective-evaluation-20261202-v1`, `-v2`, and `-v3` are
  incomplete. They must not be pooled, analysed, or cited for coverage, harm,
  calibration, or utility.
- **Gate B clarification:** the original A1--A14 table remains historical
  frozen evidence. Its later follow-up independently reports A6/A7/A8/A12/A14
  PASS, A13 INCONCLUSIVE, and A13 PID NOT TESTED. It does not rewrite the
  original table.

The shareable current summary is
`research/operational/CLAUDE_CURRENT_STATUS_20261202.md`.

## Completed cross-domain campaign (2026-11-12)

**Architectural verdict: INCONCLUSIVE.** See
`research/operational/CSC_SCIENTIFIC_DECISION.md` for exact methods and limitations.

- `results/csc-architecture-evaluation-20261112-v3/`: 324 completed runs,
  six independent workload seeds, two software domains, 9,720 production epochs,
  18,821 replayed branches, no trajectory mismatch or observed unauthorized mutation.
- Conventional whole-set admission completed 24.67%/23.33% of original measured
  sets in constrained traffic/cloud cells versus zero for FIFO/EDF/mirror-first.
  Exact paired 95% descriptive intervals on gains: 24.0–26.0/22.0–24.0 percentage
  points. This is conventional admission value, not established CSC novelty.
  Use `results/csc-architecture-exact-20261112-v1/` for exact zero-endpoint handling.
- `results/csc-sustained-evaluation-20261112-v1/`: new independent 10,000-epoch
  condition, 7,614/9,500 (80.15%) complete measured sets, 2,377 drops and 275
  failures. Source-aware replay checked 37,348 traces with zero mismatch. Late
  RSS/Python trends +218.30/+3.661 bytes/epoch do not establish a plateau.
- `results/csc-quota-evaluation-20261112-v1/`: actual 64-MiB memory/OOM and 16-PID
  EAGAIN enforcement with a surviving external observer; both owned containers
  removed. Earlier Kubernetes memory/PID dispositions remain unchanged.
- The post-collection reservation fix is locally tested only; no failed run was
  replaced, no old protocol changed and no corrected-source long run substituted.
- The existing IEEE manuscript/PDF is updated, compiled to 11 pages and visually
  inspected; `results/csc-paper-build-20261112-v2/` records its pinned inputs.
  Decision D, blocked learning, single-host and physical-validity restrictions remain.

## Current evidence boundary

## Cycle 7 O5 independent simulator comparison (2026-11-11)

Frozen protocol `research/cycle7/o5/frozen-protocol.json` preceded the single
confirmatory campaign `results/o5-sumo-evaluation-20261111T132947-f9fb82ac/`.
Six seed clusters, six scenarios, two horizons, two policies and six modes
produced 864 complete executions with zero paired production-trace mismatches.
Alternative queue MAE was 2.029 vehicles versus persistence 3.841 (47.18% lower);
paired seed-bootstrap reduction interval was 1.088–2.647 vehicles. Best-action
agreement was 77.78%, simulation-derived regret 0.235 vehicles, and mirror MAE
2.343 vehicles. Persistence won the 20-s restriction cell; hidden demand-change
error increased at 40 s; async did not reduce mean commit latency. Complete
condition/uncertainty data and generated IEEE assets are indexed by
`research/cycle7/o5/paper-export.json`. Development failures remain archived and
are not confirmatory observations. This supports only the frozen simulator
comparison; physical causal validity, Decision D and blocked learning are unchanged.

## Cycle 6 Gate A systems closure (2026-10-07)

Cycle 6 systems results come only from `results/cycle6-gate-a/local-20261007-v3/`,
final archived execution identity
`0f54874839f58ed2ecdea80ce94a9f585c61ff5bbeebd53787e5f77dac89bb82`,
Git commit `b3d2a39`. This is distinct from Cycle 5's pre-correction performance
archive, later v5 correctness-only source, and precollection/correction closures.
Frozen verification/replay verified 69 short executions, 30,000 production epochs,
65,207 branch replays, matching paired production/workload hashes, zero replay
mismatches, and zero observed unauthorized mutations.

Warm K=2 complete requested-set evidence had medians 96.22% normal, 95.78% CPU,
96.00% memory, and 93.11% storage pressure. It fell to 0.22% at 120 ms assignment
delay and 0% at 400 ms. The one-slot condition retained about 96% mirrors but no
complete K=1/K=2 evidence, supporting mirror-first reduction only in that tested
case. Physical executor high-water was 12 tasks and 43,268 serialized request
bytes, below configured limits and with no admission rejections; those bytes are
payload accounting, not resident memory. The worst observed cadence interval was
61.757 ms under warm K=2 storage pressure, so no robust/uniform or hard-real-time
cadence claim is supported.

All optional-storage-fault runs retained their 200 production epochs. Under
sustained optional-store unavailability, the bounded spool exhausted and durable
complete evidence fell to zero while production continued. This is improved
logical optional-evidence isolation under the tested fault model compared with
Cycle 5's transient append failure that could abort production; it is not
whole-disk tolerance, exactly-once persistence, or production readiness.

The preregistered 10,000-epoch continuous identity was attempted but stopped at
the frozen 2 GiB memory preflight (1,812,451,328 bytes available), before any
production epoch. It is PRE-FLIGHT BLOCKED / NOT TESTED, despite raw launcher
status `FAILED`; the frozen identity cannot be reused. Consequently, Cycle 6
does not establish the 9,500-epoch >=90% criterion, a long-run memory plateau,
or indefinitely bounded memory. See `research/cycle6/` for final tables, review,
claim disposition, and governance record.

Cycle 5 performance numbers in this file come only from the immutable 86-run
archive `results/cycle5-async/local-20261006-v1/` and its pre-correction source
identity `9e473658ebd91e004e9caa9bb02971e95db98e22b76771bc45b7e9dd783b4cba`.
Post-collection v1-v5 gates, including the final 108-test v5 gate, are
current-code correctness evidence only; they do not alter the archive's cadence,
yield, memory, storage, or resource results. The historical seven-MAJOR review
findings therefore apply to the measured source. Final v5 closure found no
CRITICAL or MAJOR current-tree blocker for a future preregistered study.

The generated [matrix report](results/matrix/REPORT.md) links the experiment
interpretation to [paired summaries](results/matrix/matrix-summary.json) and
the raw per-run artifacts. The sweep executed **15 runs, 1,500 total epochs**:
five seeds for each of K=0/1/2, 100 epochs per run, 10 warmup epochs excluded from
each summary. K excludes the mirror. All results concern the software environment.

| K | Median of per-seed median epoch time (ms) | Median of per-seed median production decision time (ms) |
|---:|---:|---:|
| 0 | 1.6169 | 0.1848 |
| 1 | 135.1413 | 0.2578 |
| 2 | 145.6411 | 0.2605 |

The indexed raw summaries and their manifest hashes are the source of record for
the table. A prior version of this document reported 4.3614/169.3680/189.9336 ms
for K=0/1/2. Those figures are preserved as an unresolved provenance record: they
do not match the current indexed matrix series and must not be combined with it or
cited as the current result. See `research/evidence/cycle1/results_analysis.md`.

Every paired seed had the same workload hash and production trajectory hash across
K. Environment audit recorded zero unexpected gateway correlation/action pairs.
The median fidelity gap was 0.75 utility units for both CSC conditions; median
discounted regret was zero. These figures are actual measurements, not design
targets. A zero median does not imply that no alternative ever appeared better;
the raw records and per-run beaten rate retain that information.

The increased latency matters: this implementation does not demonstrate the
specification's production non-interference criterion. The local harness waits
for spawned shadows between logical epochs. Its performance is evidence about
this implementation, not a measurement of a warmed distributed CSC deployment.
CPU clocks on this Windows host quantize short worker execution to zero in many
samples. Those zeros mean insufficient measurement resolution, not free compute.
Python allocation peaks are not total RSS; Windows worker RSS is null.

These RSS limitations describe the historical matrix instrumentation. Cycle 5
adds Windows current working-set/process/handle sampling; current working set
and Python allocations remain different measurements.

The [validation artifact](results/validation/validation-summary.json) includes
crash, timeout, drop, duplicate, reorder, delay, model-failure, branch-budget and
capture-skip scenarios, plus two-mirror determinism, incident horizon sweeps and
no-mirror/no-sync/model-bias controls. Fault runs retained the baseline production
trajectory. Incomplete windows were excluded rather than assigned favorable scores.
Each successful branch in the fault scenarios was replayed from saved inputs.

## Preliminary all-actions reference-fidelity smoke

The [reference-fidelity analysis](research/tables/reference-fidelity-smoke.md)
summarizes eight new runs (two seeds for each horizon/service-rate cell), with
18 measured epochs per run. Its reference replays the authored `ProductionWorld`
from the captured anchor and common inputs for every action; it does not import
`ShadowWorldModel`. This provides a check independent of the SEM, not physical
or external ground truth. Median rank agreement ranged from 0.8333 to 0.9722 by
cell, while the current epsilon threshold covered selected-alternative error in
only 0.6111 to 0.7222 of epochs by cell. The result is evidence that the current
gate is not a uniform error bound, and is not evidence for policy improvement.

The immutable raw series is at
`results/reference-fidelity/all-action-smoke-20260928`; each run was verified
against its artifacts and recorded CSC source identity before analysis. The
[verification record](research/tables/reference-fidelity-smoke-replay-verification.json)
contains eight verified runs, 640 replayed trajectories, and zero mismatches.

## Confirmatory reference-fidelity factorial

The [frozen design amendment](research/evidence/cycle2/confirmatory_factorial_amendment.md)
predeclared 36 horizon/demand/incident/mismatch cells with 20 seed/run units per
cell. The current gate, `estimated improvement > epsilon`, passed 15/36 cells
in its first evaluation and 13/36 cells in a disjoint held-out evaluation; only
11 cells passed in both. The calibration split selected multiplier 1.0, so no
changed replacement rule was found. The global decision is **D: counterfactual
validity is not established for policy use**.

Each of the evaluation, calibration, and held-out series has 720 runs, 2,160
anchors, and 6,480 action observations with verified hashes/source identity.
The reference does not import `ShadowWorldModel`, but is an authored-production
software reference rather than physical or factual ground truth. See the
[cross-holdout synthesis](research/tables/confirmatory-factorial-synthesis/cross-holdout-synthesis.md)
and [red-team review](research/evidence/cycle2/red_team_factorial_review.md). Learning remains
disabled.

The [matrix replay verification](results/matrix/replay-verification.json) checks
artifact hashes and reconstructs every successful matrix branch trajectory.
[Local test output](results/test-results.log) records unit, integration, gateway
attack, failure and replay tests. These are not the full A1–A14 container suite.

The matrix runtime sources are archived in `results/measured-source/csc`; their
hashes can be matched to the manifests. The current tree also includes a subsequent
container-compatibility fix: missing Git now produces `git_sha: null` rather than
aborting a run. That fix changes provenance collection only, not model transitions.

## Cycle 4 trust and local async evidence (2026-10-05)

The frozen trust study executed
`results/cycle4-trust/development-20261005-v1` and
`results/cycle4-trust/calibration-20261005-v1`: each 1,200 runs, 60 cells and
9,600 anchors. No candidate qualified. **Final seeds 841–860 were not generated;
Decision D remains.** Baseline passed 29/60 calibration cells. Predeclared q=.50
divergence passed 13/60, raising descriptive precision .9591 to .9840 while
reducing coverage .4274 to .1759. Its H<=20 version was equivalent; shorter
horizon cutoffs lost full-cell exposure. Shuffled divergence retained comparable
precision, limiting signal-specific claims. The reference is independent authored
software. Same-window epsilon and supplied future inputs limit this to post-window
common-input reliability, not validated online decision-time trust. See
[trust analysis](research/evidence/cycle4/cycle4_trust_analysis.md).

The preregistered async series `results/cycle4-async/local-20261005-v1` contains
150 primary and 12 resource-probe runs. Sync K=1/K=2 median cadence increased
from 147.027/163.376 ms normally to 266.100/280.209 ms under 120 ms shadow delay.
Async cadence remained near 40 ms; paired severe effects were .058 ms
[-.182,.174] for K=1 and -.129 ms [-.195,.211] for K=2. These are five-seed
descriptive local wall-clock decoupling results. Normal async median complete
evidence fraction was only .1 (K=1) and zero (K=2); deadlines and backpressure
discarded most evidence. No performance-equivalence threshold was invented.

All paired production/workload hashes matched, and archived verification replayed
3,964 successful branches with raw-summary matches. The current tree subsequently
rejects numeric overflow in malformed shadow output; it is locally tested, not
part of these measured archives. Local results do not establish resource isolation,
real-time safety, K3s containment or durable recovery. See [async analysis](research/evidence/cycle4/cycle4_async_analysis.md),
[reproducibility audit](research/evidence/cycle4/cycle4_reproducibility_audit.md),
[independent review](research/evidence/cycle4/red_team_cycle4_review.md) and
[executive summary](research/evidence/cycle4/CYCLE4_EXECUTIVE_SUMMARY.md).

Raw results are ignored by Git to avoid accidentally committing large experiments,
but remain in the workspace. Preserve `results/` with the source when archiving
this research run. No learning benefit, physical traffic benefit, or verified
hostile-container containment has been established.

## Cycle 5 systems work (2026-10-06; independently reviewed)

Every timing/yield/resource number below belongs to the immutable measured source.
Post-measurement review prompted separate current-tree queue/validation/transport
corrections whose 80-test local gate passed; independent re-review supports narrow
physical-count/reader-local closure but leaves transport and quarantine blockers;
they have no main performance
evidence and do not change the archived result interpretation.

**Question:** Can continuous local async CSC sustain comparable evidence while
preserving production cadence under finite workers/hot state and controlled
shared-resource pressure? The [preregistered protocol](research/evidence/cycle5/cycle5_protocol.md)
freezes the main 84-run pilot and 3,000/1,000-epoch probes. All **86 runs** completed
and verified against source/config/workload/artifact identities, including
**41,686 accepted-branch replays with zero mismatch**. Main production/workload
hashes matched within each seed; no production epoch was missing, and no
production error or unauthorized mutation was observed. These are software
trajectory checks, not timing equivalence or external traffic validity.

The [deterministic analysis](research/evidence/cycle5/cycle5_results_analysis.md) compares three
independent paired runs per cell, each with 180 measured epochs:

| Normal load | Cold complete fraction | Warm complete fraction | Warm complete age, median over run medians |
|---|---:|---:|---:|
| K=1 | 0.000 in every run | 1.000 in every run | 41.630 ms |
| K=2 | 0.000 in every run | median 0.994; range 0.989–0.994 | 42.141 ms |

Normal warm K=1 had no drops/expiry; warm K=2 had 12 dropped branches and no
expiry across the three measured cohorts. Warm K=1/K=2 produced about 24.6/24.5
complete records per second during production. Moderate delay yielded median
complete fraction zero, with one seed reaching 0.211/0.117; severe delay yielded
zero in all warm runs. Fixed mirror-first admission reduced median admitted and
completed K to zero under these delay conditions. Even mirrors could be lost;
preserving cadence alone did not guarantee an evidence stream.

Typical condition-median cadence remained around 40.3–40.5 ms, but aggregation
hides large failures: normal cold K=1/K=2 seed 1501 had run medians
129.592/146.090 ms. Storage warm K=2 seed 1501 had median 291.945 ms and p99
800.589 ms; the condition median of run p99 values was 67.781 ms. Its complete
fraction ranged 0.606–0.983 and partial fraction reached 0.172. The uncontrolled
host and three run units limit causal attribution; resource non-interference and
robust cadence across all tested runs are not established. CPU pressure used one
process, memory touched at most 64 MiB, and storage used flushed, non-fsync file
rewrites. These probes were measured but do not establish whole-host saturation.

The long-normal 3,000-epoch probe retained measured-cohort completeness 0.999;
the one-slot severe 1,000-epoch probe retained zero. Hot completed/duplicate rings
capped at 64 and pending epochs at 8 observed. Measured-cohort RSS minimum/end
was 34.777/37.816 MiB normally and 34.043/35.562 MiB under saturation. Positive
second-half RSS slopes were 0.332/0.241 KiB per epoch; Python current allocation
slopes were 23.44/186.14 bytes per epoch. Count boundedness was observed,
but a memory plateau or indefinite bounded memory was not established. Archives
ended near 125.186/15.321 MiB and grew linearly. Exact offline summaries load
finite histories after production, outside the hot-state claim.

Those frozen trend tables exclude the first 20 warmups. The independently hashed
supplement restores the preregistered all-online state cohort: RSS second-half
slopes **339.915/265.009 bytes per epoch**, Python current second-half slopes
**23.340/191.497 bytes per epoch** for normal/saturated probes. Both cohorts
retain positive slopes; neither establishes a plateau. Post-production exact
summary RSS sampled after reduction reached **512,155,648 bytes (488.430 MiB)**;
this is not an independently sampled RSS peak. Measured ledger/ring caps do not
directly measure the physical executor queue. The proposed OS-sampling cache
explanation was falsified by a separate 110-call diagnostic; that does not prove
general leak freedom (`results/cycle5-validation/os-metrics-cache-20261006-v2`).

The final source-bound local gate passed **66 tests in 141.372 seconds** at
`results/cycle5-gate/runtime-20261006-v2/`. The independent fault script's
**12 behavior checks passed** at
`results/cycle5-validation/faults-20261006T135732Z-3827f22a`. Physical processing
death and deliberate loss of a real completed result before coordinator acceptance
preserved all 12 production epochs, paired trajectory/workload hashes and accepted
trajectory replay. Evidence loss remained explicit. This is replacement behavior,
not durable exactly-once recovery or a cadence guarantee.

The fault study also has a negative finding: one transient CFR append error
aborted the authoritative run after **1 of 12** planned production epochs, with a
FAILED partial archive. Storage failure is not safely isolated to evidence.
Prior validation attempts/source variants are preserved; invalid pre-deadline
FAILED-count assertions were corrected without changing the evidence deadline.
See [failure and recovery](research/evidence/cycle5/cycle5_failure_recovery.md).

The deterministic [historical loss decomposition](research/evidence/cycle5/cycle5_evidence_loss_analysis.md)
preserves Cycle 4's poor yield. Warm reuse materially improved normal-load yield
within this paired pilot; delay-pressure failures and positive memory trends
remain limitations. The 200-epoch factorial/3,000-epoch longest probe does not
evaluate the specification's 10,000 consecutive epochs at at least 90% completeness.
Total CPU efficiency remains unavailable because failed/expired worker CPU
is incomplete and Windows short samples are quantized. Append-only disk evidence
grows with time. The [independent review](research/evidence/cycle5/cycle5_red_team_review.md)
reports no CRITICAL authority/fabrication finding and seven MAJOR issues for the
pre-correction measured source:
storage availability/partial-write recovery, blocking transport/shutdown,
physical cancellation queues, invalid-output worker reuse, positive memory
trends/offline cost, cadence heterogeneity and delay-coverage collapse.
Current-tree fixes for three lifecycle/transport defects passed 80 source-bound
tests in 30.089 seconds; independent re-review narrowly closes the physical count
mechanism and reader locals but keeps R2/R4 MAJOR and R9 MODERATE/open. Further
corrections passed a fresh **96-test gate in 28.181 seconds** at
`results/cycle5-validation/post-review-hardening-20261006-v2/`; later reviews and
the v5 gate supersede it only for current-source correctness. Campaign v2 has 13 checks including disposable actual
Windows tree cleanup and abort before the next condition on false cleanup
certainty. They do not revise
the measured archive. See [post-review hardening](research/archive/cycle5/post_collection_hardening/cycle5_post_review_hardening.md).

Successive independent reviews retained the physical-count/quarantine/reader-local
corrections and exposed bounded warm-lease, cold-capacity, arithmetic, cleanup,
analysis and source-copy defects. The final v5 correction passed **108 tests in
28.362 seconds** at `results/cycle5-validation/post-review-hardening-20261006-v5/`.
The [v5 independent re-review](research/archive/cycle5/post_collection_hardening/cycle5_post_review_rereview_v5.md) found no
remaining CRITICAL, MAJOR or MODERATE issue within that bounded scope and retained
one MINOR integration-test limitation. These source paths were not reported
failures in the 86-run campaign and do not change any measured number. V5 has no
corrected-source cadence, memory, storage or yield result.
Trust stays **Decision D**,
learning stays **BLOCKED**, and physical validity, hostile containment, real-time
guarantees and domain independence remain unestablished.


## Cycle 5 final closure

Cycle 5 is **CLOSED**. The immutable 86-run archive remains the sole performance source; the delivery audit verified all scheduled runs and required provenance. It supports normal-cell warm-worker evidence-yield improvement, but also preserves the delay-yield collapse, severe cadence outliers, positive memory slopes, and storage append failure that stopped production after 1/12 epochs. Named hot retained counts were capped; process memory was not demonstrated bounded.

Post-collection source fixes were validated only by v1-v5 gates. The final v5 gate passed 108 tests in 28.362 seconds and its independent bounded-scope review retained one MINOR integration-coverage limitation, with no CRITICAL/MAJOR/MODERATE current-tree finding. These tests do not revise archived performance. The repository is an adequate correctness-gated starting point for a separately preregistered Cycle 6 systems study, not a claim of resource non-interference, durable storage recovery, physical validity, hostile containment, or deployment readiness. Trust remains **Decision D** and learning remains **BLOCKED**.
