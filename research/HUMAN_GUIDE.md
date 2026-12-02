# CSC: current presentation explanation (2026-11-13)

CSC lets a production controller compare estimated consequences of other legal
actions from an anchored state. Only production can actuate. A same-action
mirror measures factual model error after the observation window; alternative
branches are non-actuating estimates. The intervention reference is SUMO-defined,
not an observed physical alternative future.

The scientific question is whether past production prediction errors help judge
the reliability of relative predictions for actions never executed online.
Accurate production replay alone cannot answer that question: common errors can
cancel in an action difference, while switching errors may be absent in KEEP.
The implementation is useful experimental infrastructure; that observation is
not a claim that shadowing, fallback or generic error-transfer limits are new.

The completed study's certificate advised on zero of 72 test windows in every
model setting. It failed its positive-method criterion. Diagnosis found finite
simultaneous bounds dominating small predicted advantages; comparators inherited
the same zero calibration-coverage target. Only 29 of 72 windows offered a strictly
beneficial alternative. That limits beneficial advice, not total advice coverage.

A new fixed development check passed on 8 independent episodes. The final
confirmatory attempt safety-stopped: 148 of 300 planned windows were verified;
152 were uncollected. Partial held-out outcomes were not analyzed for effects.
The transfer hypothesis remains inconclusive; the supported paper is an honest
negative case study/artifact, not a validated new reliability method.

Demonstrate authentic records by opening
`results/action-transfer-analysis-20261112-v1/decisions.json`: each record binds
its anchor, model, action predictions, bound, validity and abstention reason.
The associated `outcomes.json` supplies offline reference validation separately.
Show that references are absent from the online evidence payload. Invalid or
incomplete evidence is covered by the targeted advisory tests. Do not imply that
a post hoc reference was available when advice was formed. No new frontend or
production policy promotion is needed for this explanation.

Current source, protocols and exact reproduction commands:
[CSC_ACTION_TRANSFER.md](operational/CSC_ACTION_TRANSFER.md).
The previous explanations below are historical and retain their original scope.

## Historical guide through the preceding campaigns

# CSC human guide

**Status:** Current explanation including Cycle 7 O4 and independent SUMO evaluation (2026-11-11). Historical findings retain their original scope.

## What CSC is

Counterfactual Shadow Continuum (CSC) is a research prototype for asking a practical question after a controller makes a decision: "What would the model estimate for other available actions from the same starting conditions?" It runs one real production path and separate non-actuating shadow paths. Traffic production now runs in authored Junction J1 or the independent SUMO simulator. O4 separately ran a CPU-work service in controlled local Kubernetes. Neither is a road junction, field traffic controller or public-cloud reliability study.

The production path is the only authoritative path. A **mirror** repeats the same action in a shadow model so the system can measure model disagreement. An **alternative** takes a different action in that shadow model. `K` means the number of distinct alternative actions and does not count the mirror. The traffic example has three meaningful actions, so K can be 0, 1, or 2.

## How a decision is evaluated

At an epoch, CSC captures a state anchor and a bounded sequence of external arrivals. Production commits one action. Mirror and alternative branches receive the same declared anchor, action, and event window, but cannot actuate production. Once outcomes are available, CSC records comparable estimates and any model discrepancy. These shadow outcomes are useful research evidence only when their assumptions and timing are clear; they are never observed physical futures.

The current mirror error signal, called epsilon, is known only after the window it evaluates. That makes it useful for post-window analysis but not a demonstrated signal for trusting a decision before it is made.

## What Cycle 5 found

Cycle 5 compared two ways to execute shadow work in a local asynchronous coordinator:

- **Cold workers:** start a fresh process for each shadow branch.
- **Warm workers:** reuse a worker after it resets and rehydrates from the new anchor.

In the immutable 86-run local archive, warm workers greatly improved complete evidence in normal conditions. Cold K=1 and K=2 produced no complete evidence in the main measured cells. Warm K=1 completed every requested comparison, and warm K=2 had a median complete fraction of 0.994. This is encouraging for normal local conditions, not proof that CSC works under all load.

The limits matter as much as the improvement. When shadow delay was introduced, median complete evidence fell to zero. The production trajectory hashes matched for paired seed units, but some individual runs had large cadence delays. Named in-memory ledger/ring counts were capped, yet measured RSS and Python allocations still had positive late-run slopes, so process memory was not shown to be bounded. A deliberately injected storage append failure stopped production after one of twelve planned epochs. The system has an explicit bounded-admission policy, but losing mirrors and all useful evidence under pressure means general graceful degradation is not established.

## What was corrected after measurement

The measured archive was frozen. Afterwards, reviewers found several implementation paths involving worker lifecycle, transport, validation, timing arithmetic, cleanup, analysis, and copied-source checks. Those were fixed through separate v1-v5 correctness gates. The final v5 gate passed 108 tests, and its independent review found no critical, major, or moderate remaining issue within that narrow scope. One minor integration-coverage limit remains.

Those later tests make the current v5 tree a reasonable, correctness-gated starting point for a new preregistered study. They do not improve, replace, or reinterpret the measured Cycle 5 performance results. Historical review findings must be read as findings about the pre-correction archive source, not as seven current-v5 implementation blockers.

## What CSC does not claim

CSC has not established physical traffic validity, real-time safety, resource non-interference, hostile-container isolation, cloud deployment behavior, domain independence, durable storage recovery, bounded process memory, robust cadence, or useful delayed evidence yield. The code's local process boundaries are not safe for hostile third-party code.

Trust in alternative counterfactual outcomes remains **Decision D**: the required validity gate did not pass. Learning remains **BLOCKED**: no policy learner is implemented or authorized by the evidence.

## What O5 adds and what remains unproven

SUMO provides an independently implemented traffic simulator. CSC now captures
current queues and past insertion rates, predicts without seeing future demand,
and compares those estimates with separately restored SUMO alternatives. Six
new seed units produced 864 complete mode executions with identical production
trajectories across paired modes. The calibrated queue model beat a simple
persistence baseline on average: 2.029 versus 3.841 vehicles absolute error.
But it chose the simulator-best action only 77.78% of the time, and persistence
won one restricted-approach condition. Longer hidden demand changes increased
error. All failures and negative conditions remain visible in the paper.

This establishes a bounded simulator comparison, not what an untaken action
would truly do on a real road. The mirror still reports disagreement after the
window. O4 remains a separate completed, single-host Kubernetes demonstration.
Decision D and blocked learning/policy promotion remain. Physical validation,
prospective trust, sustained operation and whole-host containment remain outside
these completed milestones; no additional O4/O5 run is needed.

For the current technical state read [RESEARCH_CONTEXT.md](RESEARCH_CONTEXT.md), [RESEARCH_STATUS.md](RESEARCH_STATUS.md), and [CLAIM_EVIDENCE_MATRIX.md](CLAIM_EVIDENCE_MATRIX.md). For exact measured numbers read [RESULTS.md](../RESULTS.md) and the immutable result archive.

## Cycle 6 deployment boundary

Gate B deployed the frozen digest on three emulated Docker Desktop Kubernetes
nodes after deterministic per-node image preload. The final campaign completed
all 14 registry rows: eight passed, two failed, one was inconclusive, one was not
tested, and two were not applicable. VAB and selected token, network, filesystem,
and capability boundaries were directly demonstrated. A6 did not reach the
interlock, A12 did not isolate DNS from external contact, A13 did not exercise
its memory/PID limits, and A14 observed no CPU throttling. Authoritative audit
count remained zero. All logical nodes shared one physical host, hostile
containment as a whole is not established, trust remains Decision D, and learning
remains BLOCKED.

## Separate Gate B authorization/resource follow-up

The original failures above were not rewritten. A new experiment added Redis as
an epoch-assignment store and NATS as a branch-result bus. Workers could read
their own assignments and publish their own results, but real broker checks
denied access to protected records and other subjects. The receiving code still
rejected wrong identities, signatures, anchors, epochs and repeated messages.
These results stayed estimates and never gained production authority.

Valid production requests finally reached the existing one-plan-per-epoch
interlock: each tested epoch accepted one request and rejected duplicates.
A quarter-core shadow quota produced measurable throttling while all sixty
normal/pressure production plan commits succeeded. This single-host observation
does not prove latency non-interference. DNS and prohibited contact were tested
separately with working positive controls.

A bounded memory test did trigger an OOMKilled pod, but also killed the observer
before its required counters were captured. A13 is therefore inconclusive;
the large shared PID allowance was not exhausted. Evidence and final
dispositions are at
`results/gateb-followup-20261111T094758Z-5d8f70e4/analysis-01/verified-results.json`.
All temporary namespaces were removed. Trust remains Decision D and learning
remains blocked; no physical or TRL claim changed.
