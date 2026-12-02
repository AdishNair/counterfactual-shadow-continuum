# Final publication-cycle independent review handoff (2026-11-13)

**Current scientific outcome: D ? insufficient novelty or evidence for a stronger
publication claim. Factual-to-alternative reliability transfer remains INCONCLUSIVE.**
The completed certificate failed its positive-method criterion. The final
confirmatory attempt is incomplete; corrected-source sustained performance was
not measured. The strongest supported package is a negative simulator case study
and auditable artifact. This is the current conclusion; the November12
architectural handoff below is preserved as historical evidence.

This document is the final task of the authorized publication cycle. No new
experiments, mechanism changes, scientific pivots or implementation cycles follow
its completion automatically. Review independently and adversarially: Codex's
verdict is not evidence. Decision D, production-only actuation and blocked
learning/policy promotion remain. Publication, public artifact release, payment,
authorship approval and conference compliance have not occurred.

## A. Objective and the frozen final question

CSC's original objective is to investigate alternative decisions from a common
state without granting shadow branches production authority. Traffic is one
laboratory domain; cloud replica queueing is another software portability case.
The contribution sought in this final cycle concerns reliability of evidence
about unexecuted actions, rather than a new scheduler or traffic optimizer.

Let e_p = predicted production utility minus simulator-reference production
utility, e_a the corresponding alternative error, and e_Delta = e_a - e_p.
An accurate factual mirror does not identify e_Delta. Shared errors can cancel;
action-specific dynamics may be absent under the production action. This is a
known conceptual limitation, not a new CSC theorem.

Exactly one final hypothesis was fixed: the most recent completed factual
residual provides more incremental MAE value for predicting absolute
differential error under shared service-rate perturbation than under
transition-specific perturbation. The primary contrast averages two magnitudes
within each family and pairs all conditions/windows within an independent
seed/demand-plan episode. Support requires a practical effect of at least .25
vehicles and a paired episode-bootstrap interval above zero. No confirmatory
effect is available because collection stopped. The contribution category was
fixed as an empirical-characterization candidate, with the narrower
artifact/student/workshop route when evidence or distinction is insufficient.

The current protocol, prior-art matrix, feature contract, diagnosis and exact
reproduction commands are in [CSC_ACTION_TRANSFER.md](CSC_ACTION_TRANSFER.md).
Current authority is [RESEARCH_STATUS.md](../RESEARCH_STATUS.md),
[CLAIM_EVIDENCE_MATRIX.md](../CLAIM_EVIDENCE_MATRIX.md) and
[CSC_SCIENTIFIC_DECISION.md](CSC_SCIENTIFIC_DECISION.md), ahead of historical text.

## B. Actual implementation added or reused

The existing [csc/](../../csc/) runtime was unchanged throughout this final cycle;
its hashes still match the final source freeze. Production authority, the common
worker entrypoint, bounded lifecycle, PendingShadowLedger, OutcomeComparisonEngine,
ActuatorGateway, storage and prior Redis/NATS integrations retain their earlier
scope. None of those integrations was started for this study.

- [csc/sumo_interventions.py](../../csc/sumo_interventions.py): existing five-action
  contract, exact snapshot/fork reference, pending insertion accounting and legal
  single-switch continuation. The reference is SUMO-defined, not physical truth.
- [csc/advice.py](../../csc/advice.py): existing domain-neutral strict evidence
  codec, episode-max normalized optimistic-error quantile and non-actuating
  ADVISE/ABSTAIN output. It has no production-write endpoint. There is no separate
  additive temporal margin in the measured implementation.
- [action_transfer_study.py](../../experiments/action_transfer_study.py): narrow
  extension to accept frozen configurations and a declared keep/queue production
  policy. Default callers retain their original behavior. Existing reference,
  gateway, workers, metrics, cleanup and resource monitor are reused.
- [action_transfer_diagnose.py](../../experiments/action_transfer_diagnose.py):
  deterministic post hoc opportunity/prediction/bound/threshold diagnosis. It
  does not modify any certificate or old data.
- [factual_transfer_study.py](../../experiments/factual_transfer_study.py): finite
  source/config/package freeze, disjoint seeds and existing collector entrypoints.
- [factual_transfer_analyze.py](../../experiments/factual_transfer_analyze.py):
  chronological feature projection, differential errors, training-only error
  estimators, context-stratified development-residual permutation, paired episode
  contrast, calibration/advice/risk-coverage exports. Its confirmatory path refuses
  failed raw collection. It was not run on the partial confirmatory archive.
- [factual_transfer_publication.py](../../experiments/factual_transfer_publication.py):
  immutable-input tables/figures. Its blocked-confirmation export reads completed
  study/development evidence and partial verification counts, not partial effects.
- [sustained_study.py](../../experiments/sustained_study.py): accepts the corrected
  runtime source closure, snapshots driver helpers and enforces the existing
  floor plus startup reserve. The new attempt was blocked before child startup.
- [tests/test_factual_transfer.py](../../tests/test_factual_transfer.py),
  [tests/test_action_transfer_diagnose.py](../../tests/test_action_transfer_diagnose.py)
  and existing model/intervention/local-worker/reservation tests: 18 focused
  checks passed. A synthetic analysis integration check verifies accounting and
  serialization only; it is not SUMO or scientific confirmation.

Online data flow: anchor -> same production action and model alternatives ->
validated estimates -> features from current context and *past completed*
production observations -> advisory gate -> immutable evidence record. Only the
separate offline evaluator sees all current simulator intervention outcomes.
Reference replay reproduces the factual SUMO action; it does not mean the
analytical mirror is accurate. Cloud queueing reuse remains software portability,
not cross-domain certificate validation or physical cloud scaling.

## C. Evidence and source identities

All paths below are relative to the repository root. Archives are immutable.

| Study/category | Protocol/source and command family | Actual evidence and interpretation |
|---|---|---|
| Completed advisory study | `results/action-transfer-freeze-20261112-v2/`; collect/verify/analyze from its copied source using the pinned SUMO Python | `results/action-transfer-evaluation-20261112-v3/`, verification-v3 and analysis-v1. 80 episodes/240 windows; 4,800 model branches; 1,200 references; 240 factual replays; 6,800 hashes checked. Four settings share24 test units and24 shift units. |
| Exploratory zero-coverage diagnosis | `python -m experiments.action_transfer_diagnose` with the completed raw/analysis paths and fresh output | `results/action-transfer-diagnosis-20261113-v2/`. Finite rank19/20 episode-max bounds dominate positive advantages. Selector zero coverage is inherited from the full calibration target. V1 preserves a source-copy failure. No new labels or gate retuning. |
| Bounded development | `results/factual-transfer-development-freeze-20261113-v1/`; `experiments.factual_transfer_study collect`, existing verifier and new analyzer | `results/factual-transfer-development-20261113-v1/`, development-verification-v1 and development-analysis-v1. Eight fresh seeds/24 windows; 480 worker branches,120 references,24 exact replays;751 hashes verified. Gate passes; transfer proxy -.031425 vehicles is not positive confirmation. |
| Sole final confirmation, PARTIAL | `results/factual-transfer-final-freeze-20261113-v2/`, SHA `0dbaf10ffe47742d07763afc507a5e6cdf9dd51624d52394a59e0070a70cc5d2`; collect from its copied source | `results/factual-transfer-final-evaluation-20261113-v1/`. Planned16 train/20 calibration/32 test/32 shift seeds; three windows and four paired settings. Stops at717.151s on memory. Partial verification-v1 checks148/300 windows,2,960 branches,740 references,148 factual replays and4,240 hashes;152 windows missing. No partial effect estimate. |
| Corrected-source sustained, BLOCKED | `results/csc-sustained-corrected-freeze-20261113-v1/`; `python -m experiments.sustained_study execute --frozen ... --output ...` | `results/csc-sustained-corrected-evaluation-20261113-v1/`: zero epochs. Available2,330,169,344 bytes versus2,550,136,832 required; deficit219,967,488. The old80.15% result remains older-source performance. |
| Publication evidence | `experiments.factual_transfer_publication`, completed inputs only | `results/factual-transfer-paper-export-20261113-v2/`; numeric plot data identical to v1, caption corrects normalized quantile to dimensionless. |
| Reproduction and closure | source/manifest map, test fixture supplement and unchanged core proof | `results/factual-transfer-reproducibility-20261113-v2/`; `results/factual-transfer-closure-check-20261113-v1/`. No public release or independent reproduction badge. |

The confirmation observer stopped at2,118,463,488 available physical bytes,
29,020,160 below the fixed2GiB floor. Disk was sufficient; elapsed time was below
its2400s timeout. Startup reserve384MiB was not lowered. Owned-tree cleanup
reported no errors and an OS check found no study workers left. Host RAM varied
substantially during the session. No unrelated application was terminated.
No further confirmation retry or favorable regime was selected.

The original completed-study manifest remains
`d18a5f42afc58f6130e5cfadf29f02b4c5df7fafa67ec8565e22b94db2c3caec`;
the partial final manifest is
`8d1b5f478d0367ac774d4f5e5a139c1324c7b8bc2244a7057de492638360a960`.
Hash/metric/provenance verification is not physical validity or re-execution of
every simulation. The final source copy omitted one optional test-fixture import;
the reproduction map supplies that unchanged file with its earlier frozen hash.
It must be added only to a disposable source copy, not an immutable freeze.

## D. Supported findings and their limits

The full completed-study certificate advised on0/72 test windows in every model
setting, failing the50% criterion. Harm/advice is undefined. The pooled
full-minus-calibration-selected-comparator utility contrast is -.032986 vehicles,
95% whole-episode interval[-.084635,0]. Shift yields only3/72 advice in one
setting, including one harm. These outcomes neither demonstrate benefit nor
equivalence. No positive method claim is supported.

Only29/72 test and32/72 shift windows offer a strictly beneficial alternative.
Those counts constrain beneficial recommendations, not total coverage: ordinary
50% coverage can include harmful or non-beneficial advice. Positive learned top
predictions occur in28--33 test windows, including7--11 harmful ones. Every
positive full-gate candidate is blocked. The calibrated score is finite and
second-largest among20 episode maxima. There is no demonstrated arithmetic
bug; bounds and inherited comparator thresholds explain the collapse alongside
imperfect predictions and limited headroom. All diagnosis is exploratory.

The final factors use shared rate .75/.5 with transition credit1 and transition
credit .5/0 at rate1, relative to a declared analytical(1,1) baseline. Higher
measured development factual MAE increases1.909 vehicles for shared rate;
higher transition differential MAE increases .793. KEEP estimates are invariant
to transition credit. These factors are not known distances from true physical
parameters, common errors are not identical additive terms, and parameter
changes may compensate other model errors. The development proxy does not show
incremental mirror benefit. The confirmation is incomplete, so neither the
primary transfer claim nor a robust original failure characterization is established.

## E. Closest work and novelty review

See the compact matrix in [CSC_ACTION_TRANSFER.md](CSC_ACTION_TRANSFER.md) and
its verified primary-source captures. Key comparisons:

- [Boyer et al.,2025](https://doi.org/10.1002/sim.70287) already demonstrate factual/counterfactual validation ranking reversal under identifying assumptions.
- [CausalSim,NSDI2023](https://www.usenix.org/conference/nsdi23/presentation/alomar) handles intervention-dependent traces using randomized traces and latent structure.
- [On-Policy Model Errors,ICLR2022](https://openreview.net/forum?id=81e1aeOt-sd) combines observed transitions with modeled changes to other state/action pairs; off-policy error still depends on that change model.
- [SPIBB,ICML2019](https://proceedings.mlr.press/v97/laroche19a.html) establishes baseline bootstrapping under data-support constraints.
- [Conformal Off-Policy Prediction,AISTATS2023](https://proceedings.mlr.press/v206/zhang23c.html) uses positivity/identification and pseudo-policy weighting, not a single deterministic factual action as sufficient evidence.
- [Conformal Risk Control,ICLR2024](https://openreview.net/forum?id=33XGfHLtZg) and [SelectiveNet,ICML2019](https://proceedings.mlr.press/v97/geifman19a.html) precede calibrated selection/fallback.
- [Veritas,SIGCOMM2023](https://doi.org/10.1145/3603269.3604828) has a2022 preprint; do not confuse preprint year with publication year.
- [Policy-coupled counterfactual decisions,2026 preprint](https://arxiv.org/abs/2607.02206) directly overlaps utility certificates; peer-reviewed status is not asserted.

PARTIALLY DISTINCT is a cautious gap assessment, not proof of priority. No new
transfer theorem or generic failure principle is claimed. A case-study artifact
can be useful without meeting the novelty threshold of a stronger systems venue.

## F. Manuscript, presentation and reproduction

The canonical [main.tex](../cycle7/paper/main.tex) and [main.pdf](../cycle7/paper/main.pdf)
now present one empirical story, rather than infrastructure integration as
novelty. Prior source/PDF/bibliography/notes are backed up at
`results/factual-transfer-manuscript-before-20261113-v1/`. The new draft includes
explicit error definitions, timing rules, reference semantics, a threat model,
negative/blocked findings, verified related work and substantive AI disclosure
in Methods as well as the end disclosure.

Final build: `results/factual-transfer-paper-build-20261113-v5/`; final inspection:
`results/factual-transfer-paper-inspection-20261113-v2/`. All six rendered pages
were inspected;15 fonts embedded, no Type3 fonts, missing references or overfull
boxes. One harmless underfull paragraph warning remains. A preceding build
host timeout is preserved; same-input compilation then passed. No outcome or
method changed to obtain a build.

Short presentation: [HUMAN_GUIDE.md](../HUMAN_GUIDE.md). Minimal dependency,
source-copy, test, verification, analysis, figure and build commands:
[CSC_ACTION_TRANSFER.md](CSC_ACTION_TRANSFER.md), plus the
[reproduction map](../../results/factual-transfer-reproducibility-20261113-v2/README.md).
Use fresh output identities; the partial final attempt is not a valid input to
confirmatory analysis. No Docker/brokers are needed. The frozen collector rejects
different package/binary/platform identities. Named authors must approve public
availability and a license before any artifact upload.

The [revision notes](../cycle7/paper/REVISION_NOTES.md) verify PADS2027,
ACM/SPEC ICPE2027 and conditional ANNSIM2027 routes from official sources.
Six IEEE pages is not ACM/SCS template compliance. Author identities remain;
no venue/track, funding/attendance, release or submission decision is made.
The current ACM policy requires AI use in conducting research in Methods and
substantial accountable human contributions. The2027 ANNSIM author kit is not
fully available; do not infer its requirements from2026 documents.

## G. Adversarial review questions for Claude

1. Does anything here exceed known factual/counterfactual validation and on-policy-correction results?
2. Is the negative case study or artifact sufficiently differentiated for any proposed track?
3. Is Outcome D justified, or does the evidence support a stronger or weaker scoped claim?
4. Are zero coverage, undefined harm/advice and oracle beneficial opportunities interpreted correctly?
5. Does inherited zero comparator coverage invalidate any superiority inference still present?
6. Is the max-over-episode quantile implemented and described with the correct units and assumptions?
7. Do feature timing, offline labels and context-stratified placebo avoid current-window leakage?
8. Are the development factors genuinely informative given error cancellation and their analytical baseline?
9. Is the differential-error estimator a credible comparator, with matched outcome predictions and information?
10. Are independent units and bootstrap/power limitations stated honestly, especially shared conditions and cross-fitted development estimates?
11. Is declining confirmation from resource-truncated held-out data correct, and are failures/missing windows fully counted?
12. Are reference exactness, source integrity, physical validity and operational containment clearly separated?
13. Does the paper or guide overstate any result, cross-domain effectiveness, runtime performance, novelty or publication readiness?
14. What substantive human scientific/authorship review and venue-specific changes are mandatory before submission?

Do not defer to Codex, invent missing evidence, retune on held-out outcomes or
initiate another research cycle during this review. Challenge the manuscript's
publication competitiveness, including whether a workshop/student/artifact route
still lacks enough original insight. Scientific blockers are missing confirmation,
unproven distinction and missing corrected sustained measurement; optional future
engineering improvements must not be presented as completed research.

## Historical November12 handoff (unchanged)

Current inspected PDF SHA-256: `ffc13aecbdba13cb0f66847fc68c125fb444ad8f1ca1899442cac763dab15766`.

# CSC independent technical and scientific review handoff

**Status:** Final handoff, 2026-11-12. Feasible implementation, collection,
analysis and manuscript work in this campaign is complete. No experiments or
implementation cycles are to follow this document automatically.

**Primary architectural verdict: INCONCLUSIVE.**

Review this conclusion adversarially. Do not defer to Codex's interpretation.
Passing tests, a working integration and a compiled paper do not establish novelty.
In particular, decide whether the evidence warrants STOP rather than INCONCLUSIVE.
Decision D and the learning/policy-promotion prohibition remain unchanged.

Repository: `C:\Users\Adish\HelloCode\CC_CP`. Read-only review needs no cluster
startup, paid resources or new experiment. Start with this handoff and
[the scientific decision](CSC_SCIENTIFIC_DECISION.md), then retrieve only the
specific source/raw evidence needed. Changing historical protocols/results or
rerunning until favorable outcomes is prohibited.

## A. Vision, hypotheses and conclusion

CSC's objective is a reusable decision-evaluation architecture: capture a decision
state, preserve one authoritative production action, and estimate distinct untaken
actions through non-actuating branches with bounded execution and explicit
provenance, deadline and evidence-loss semantics. Traffic is an evaluation domain,
not the architectural identity. A mirror repeats the production action in a model;
K counts distinct alternative actions and excludes mirrors.

The research questions were:

- **H1:** obtain more timely, valid complete comparison evidence under a matched
  resource budget than conventional evaluators/schedulers.
- **H2:** past mirror observations add prospective reliability information beyond
  context and ordinary error history.
- **H3:** reuse the same authority/lifecycle/provenance/admission implementation
  across different domain states, actions, models, metrics and input semantics.

H3 now has actual local execution evidence in two software domains. H1 identifies
a benefit from conventional whole-set admission, not a distinctive CSC scheduler.
Mirror-first has no consistent advantage. H2 has post-hoc diagnostics only;
incremental prospective information is not established. A separate sustained
condition exposes evidence loss, failures and positive memory trends. These
findings do not justify GO or an operational/TRL upgrade. The selected verdict
is INCONCLUSIVE because a distinctive contribution and prospective mirror value
remain unestablished; the data do not prove that every narrower contribution is
impossible. Challenge that reasoning independently.

## B. Actual implementation and data flow

### Directory map

| Location | Responsibility |
|---|---|
| [csc/](../../csc/) | Runtime contracts, coordination, workers, authority, adapters, storage |
| [experiments/](../../experiments/) | Executable protocols, collection, replay, statistics and reports |
| [tests/](../../tests/) | Local software correctness/fault fixtures, not scientific replication units |
| [docs/DOMAIN_INTERFACE.md](../../docs/DOMAIN_INTERFACE.md) | Implemented seam and broader historical proposal |
| [deployments/](../../deployments/) | Separate Kubernetes/image/containment fixtures |
| [research/cycle7/paper/](../cycle7/paper/) | Canonical IEEE LaTeX, bibliography, table inputs, figures, PDF/build tools |
| [results/](../../results/) | Unique immutable evidence roots, copied sources and per-run manifests |
| [research/operational/](.) | Current campaign protocols, decision, source index and this final handoff |

`research/evidence/` and `research/archive/` are historical; do not recursively
ingest them as current truth. The working tree already contained extensive
uncommitted work. Nothing was committed, pushed, reset, stashed or broadly deleted.
Git HEAD alone does not identify measured code: copied source SHA-256 maps do.

### Shared execution core

- [contracts.py](../../csc/contracts.py): `Config`, `Branch`, `Anchor`,
  `StateCaptureEngine`, canonical JSON and hashes. Legacy J1 anchors retain schema
  1; new cloud anchors use schema 2 with an allowlisted domain ID. Branch/config
  IDs default to legacy traffic. Runtime source manifests declare contract 2.
- [domains.py](../../csc/domains.py): first-party state/event decoding, actions,
  site identity, production/model routing, metric validation and distance. It is
  an allowlisted registry, not arbitrary code imported from serialized input.
- [runner.py](../../csc/runner.py) `run` selects the existing synchronous traffic
  path or [async_runner.py](../../csc/async_runner.py) `run_async`. Cloud requires
  asynchronous coordination. The same async loop serves both domains.
- [branches.py](../../csc/branches.py): `MultiBranchScheduler`, `BranchManager`,
  `execute_shadow`, `outcome`. The manager owns physical workers/transports and
  validates identity, anchor, window, metrics, runtime and input hashes before reuse.
- [executor.py](../../csc/executor.py): `BoundedExecutor` caps physical items and
  serialized assignment bytes, retaining permits until physical removal. FIFO
  and stable nonpreemptive EDF share this implementation.
- [worker.py](../../csc/worker.py), [warm.py](../../csc/warm.py): one-shot and
  reusable subprocess entrypoints; `WarmSession`/`WarmProcess` hydration, fresh
  input/model state, RNG/environment checks, recycling and suspect-worker disposal.
- [pending.py](../../csc/pending.py): `PendingShadowLedger` owns bounded pending
  epochs, requested/admitted/completed accounting, admission, deadline expiry,
  duplicate/late handling and ordered evidence finalization. It owns no actuator.
- [compare.py](../../csc/compare.py): domain utility, comparable-outcome joins,
  post-window mirror gap and regret diagnostics. Incomplete requested sets cannot
  produce complete-comparison regret. These calculations do not establish trust.
- [safety.py](../../csc/safety.py): `TokenIssuer`, `ActuatorGateway` and
  `VirtualActuator`. Tokens bind production identity/action/site/epoch/expiry;
  the lock-protected gateway admits one authoritative plan per epoch. Worker
  requests contain no production capability or issuer key.
- [store.py](../../csc/store.py): `KnowledgeStore`, unique run directories,
  required journals, bounded optional evidence spool/writer and artifact manifests.
  Durable archive growth is intentional; bounded hot counts do not bound RSS.
- [replay.py](../../experiments/replay.py): source/artifact checks followed by
  domain-aware replay. Use the measured source copy, not merely current code.

Data flow is: capture immutable anchor → select production/action set → authorize
production through the gateway → record production result and declared inputs →
dispatch serialized nonproduction assignments → validate worker returns → ledger
deadline/completeness checks → domain utility/comparison → append-only evidence.
In the async mode production does not await shadow completion; coordinator I/O,
polling, host contention and shutdown still consume resources.

### Domain-specific semantics

**Traffic:** [world.py](../../csc/world.py) has independent production/fluid
transitions for J1. State contains two queues, phase/age, past arrivals, policy
and watermark/RNG data. Actions are NS_GREEN/EW_GREEN/BALANCED. Queue/vehicle-tick
utility and divergence retain traffic units.

**SUMO:** [sumo_adapter.py](../../csc/sumo_adapter.py) implements the specialized
straight-intersection contract, capability-bound TraCI production, current/past
aggregate capture and forecast-only fluid prediction. A trusted offline evaluator
owns future routes/microstates for simulator references. The historical O5 harness
is a separate threaded simulator evaluation; it is not retroactively a shared
BranchManager experiment. Its 864 executions/six seeds remain independent simulator
evidence, not physical counterfactual truth or architecture-caused prediction gain.

**Cloud queueing:** [cloud_domain.py](../../csc/cloud_domain.py) has `CloudState`,
`CloudEvent`, `CloudProductionWorld`, `CloudModel` and `cloud_metrics`. Actions select
1/2/3 replicas, with two-tick scaling delay and a finite 256-request queue. A tick
is one second; each replica supplies one CPU-second/tick. Remaining request work
and timestamps are software-world state. The fluid model uses past mean service
time. Completion latency is one-second resolution and completion-conditioned;
unfinished queue state is explicit. Zero-completion latency summaries use zero
sentinels and must be read with completion counts, not as zero-latency service.
The SLA threshold is 2 s. Utility is minus completed SLA violations, rejections,
terminal queue and 0.1×replica-seconds, a normalized objective rather than money.

Cloud/J1 native experiments consume declared realized workload replay, not a
prospective future-arrival forecast. The same captured software-state semantics
are not validated as physically observable cloud-service snapshots. Cloud results
are software estimates/observations, not Kubernetes replica scaling evidence.

### Deployment fixtures are separate

[gate_b_transport.py](../../csc/gate_b_transport.py),
[gate_b_followup.py](../../csc/gate_b_followup.py) and deployment/experiment fixtures
provide Redis assignment ACLs, authenticated NATS subjects, per-worker result MACs
and row-specific authorization/network/resource evidence. They lack TLS and
established HA/durable exactly-once recovery, and have not been generalized to
the new cloud queueing domain. The local comparison requires neither broker.

The older [cloud_pilot_coordinator.py](../../csc/cloud_pilot_coordinator.py)
compares CPU-work HTTP services at declared replica counts. Its O4 controlled
deployment is not the shared-core cloud decision study. Keep these implementations
and their provenance distinct.

## C. Campaign changes and software validation

The versioned seam extracted only domain semantics, retaining principal
coordination/security/lifecycle code. Conventional FIFO and whole-set admission
were made explicit; EDF and deadline patterns were added only to make a fair,
discriminating scheduler comparison possible. The experiment's source-frozen
`ordered_plan` changes submission order after assigning identities; it does not
change the requested action set or production decision. No predictor was tuned.

V2 was verified unchanged but not collected: mirror-first submissions/common
deadlines could not distinguish its main policies. Fixtures establish the v3
differences before collection: FIFO admits an alternative where mirror-first
admits a mirror; queued FIFO order [long,urgent] differs from EDF [urgent,long].
No favorable performance outcomes selected the v3 workloads.

The sustained run exposed 275 generic RuntimeError failures in 138 epochs, starting
at epoch 100. Source review and a deterministic failing fixture found a concrete
reservation bug: a spawned-but-not-ready worker was counted both as owned and
constructing. Current code tracks initializing owned workers separately for
capacity arithmetic, while retaining construction/closing/cleanup ownership.
An initial correction did not pass a cleanup check; the final correction passed
41 affected checks and a full gate of **223 test executions** in 82.678 s.

- Negative reproduction: `results/csc-reservation-reproduction-20261112-v1/`.
- Final gate/source hashes: `results/csc-postcollection-gate-20261112-v1/`.
- Measured/current runtime difference: **only csc/branches.py** within the v3
  recorded closure, independently checked after the final gate.

The archive records exception class rather than detailed cause, so not every one
of the 275 failures can be attributed to this defect. No corrected-source long
run replaced the negative data. Tests support the correction's bounded scope;
they do not provide corrected-source performance evidence. Discovery includes
imported fixture test executions; test count is never an independent research n.

## D. New experimental evidence

### Matched architecture campaign

- Protocol: [CSC_COMPARATIVE_PROTOCOL_V3.md](CSC_COMPARATIVE_PROTOCOL_V3.md).
  V2 is unchanged at SHA-256
  `7e7f562241b9900ebd08ae025793b1febd35198c4d9dc71b0268735e429f439f`.
  The previously intended v1 evaluation output remained unused.
- Measured package: `results/csc-architecture-freeze-20261112-v3/`.
  `frozen.json` SHA-256:
  `89f9b89f9cb7bbb18733296c310f5f7b46bd1c92dac63153446fdac677ddb5d9`.
- Actual parent command:
  `python -m experiments.architecture_study collect --frozen results/csc-architecture-freeze-20261112-v3 --output results/csc-architecture-evaluation-20261112-v3`.
- Raw: `results/csc-architecture-evaluation-20261112-v3/`.
  Archive manifest SHA-256:
  `b84830e3da7865a1d4f9c6f311f258c69b72aec4a9e513f3bfdba1cf1272ad91`.
  Every child command, stdout/stderr, 250-ms host monitor and result is in `control/`;
  native directories hold config/source identities, anchors, inputs, branch/lifecycle
  records, resource samples and artifact hashes. All 324 planned runs completed.
- Design: six independent workload seeds, two domains, six operating cells and
  four policies = 288 matched runs, plus 36 production/single-shadow/no-mirror
  cost ablations. Each run has 30 epochs, first five warmup, six-tick horizon.
  Original requested-set denominators retain rejected, omitted and missing work.
  K/mirror ablations change requested evidence and are not equal-request superiority.
- Budgets: 1/3 workers, K=1/2, 20/40-ms pacing, 0/30/120-ms injected assignment
  delay, 100/300-ms deadlines (one cell cycles 300/80/150 ms), 3/12 item capacity.
  All policy comparisons hold these quantities and input/action sets matched.
- Results: 9,720 production epochs, 18,821 accepted branch replays, zero replay or
  trajectory mismatch and zero observed unauthorized production mutation. Across
  all runs: 9,101 completed speculative branches, 11,425 dropped, 5,034 expired;
  2,978 late events are a subset disposition, not extra requested assignments.
  No FAILED/TIMED_OUT speculative branches were recorded in this short campaign.
- Analysis: `experiments/architecture_study.py` →
  `results/csc-architecture-analysis-20261112-v3/`; detailed secondary metrics,
  code counts, table and plots from `experiments/architecture_report.py` →
  `results/csc-architecture-report-20261112-v3/`.

Mean timely complete requested-set percentages (six seed units per cell):

| Condition | Traffic FIFO / mirror-first / EDF / whole-set | Cloud FIFO / mirror-first / EDF / whole-set |
|---|---|---|
| Normal | 100 / 98 / 100 / 92 | 86.67 / 96.67 / 95.33 / 98.67 |
| Partial capacity | 0 / 0 / 0 / 24.67 | 0 / 0 / 0 / 23.33 |
| Heterogeneous deadlines | 8 / 8 / 2.67 / 8 | 8 / 8 / 0 / 8.67 |
| K=1 fast pacing | 28 / 32 / 29.33 / 32 | 30.67 / 23.33 / 28 / 32 |
| 120-ms overload | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Short deadline | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

Only partial-capacity whole-set gains meet the declared local criterion: 24.67 pp
traffic [24.0,26.0] and 23.33 pp cloud [22.0,24.0], descriptive seed-bootstrap
intervals. Complete sets/provisioned worker-slot second including drain were
5.67/5.27 versus FIFO zero. This is a provisioned capacity proxy, not total CPU,
energy or monetary cost. Startup/unobserved model CPU are not silently zero.
Overload offers about 74 assignments/s in the recorded runs versus an ideal
upper capacity of 25/s at three workers/120 ms. Ordinary overload explains collapse.

Arithmetic audit: the frozen basic analysis already gives a zero lower endpoint
for cloud-normal whole-set gain. The detailed report's seed ordering gave
1.85e-17; `architecture_exact_contrasts.py` uses integer completion counts with
the same detail-report bootstrap draws to obtain exactly zero. Outputs are in
`results/csc-architecture-exact-20261112-v1/`; original reports remain untouched.
Use the frozen basic report for primary intervals. The supported partial-capacity
intervals agree. Six-seed cellwise intervals are descriptive, not familywise
discovery, equivalence or epoch-independent inference.

### Independent sustained study

- Protocol: [CSC_RESOURCE_PROTOCOL.md](CSC_RESOURCE_PROTOCOL.md); frozen config/
  method at `results/csc-sustained-freeze-20261112-v1/`, spec SHA-256
  `0aa620d763a3ea22a8eaff85d788f17d172357f5e43e99e2d128b2ada866a4ed`.
- Command: `python -m experiments.sustained_study execute --frozen results/csc-sustained-freeze-20261112-v1 --output results/csc-sustained-evaluation-20261112-v1`.
- One independent run unit, new seed 94729, 10,000 J1 epochs, first 500 warmup,
  three warm workers, K=2+mirror, 40-ms pacing, one-second evidence deadline.
  Uses copied v3 runtime with canonical mirror-first submissions. The historical
  Cycle 6 continuous identity remains CLOSED NOT TESTED, not replaced.
- Independent parent sampled every 500 ms, with the unchanged 2-GiB host/disk
  floor and 1,200-s timeout. Minimum observed host available memory was
  3,404,341,248 bytes. No safety stop occurred.
- Raw/analysis: `results/csc-sustained-evaluation-20261112-v1/`; native run
  `continuous-94729/`. Analysis method `experiments/sustained_study.py` copies its
  method/config/protocol before collection; OLS windows were fixed in advance.
- 7,614/9,500 measured complete sets = 80.15%; 27,348 completed speculative
  branches, 2,377 drops, 275 failures. Production completed all 10,000 epochs.
- Source-aware replay: `results/csc-sustained-replay-20261112-v1/`: 37,348
  reported traces replayed, 2,652 incomplete branches skipped, zero mismatches,
  artifact and 17-file native source identity verified.
- At most three owned workers, twelve inflight tasks, 43,164 assignment bytes and
  sixteen pending epochs. Late RSS/Python OLS slopes +218.30/+3.661 B/epoch;
  native archive 449,345,109 bytes, late growth about 44,442 B/epoch. This finite
  observation does not establish a memory plateau or indefinite boundedness.

### Memory and PID enforcement

- Same resource protocol; method `experiments/resource_quota_study.py`.
  Actual command: `python -m experiments.resource_quota_study --output results/csc-quota-evaluation-20261112-v1`.
  Raw: `results/csc-quota-evaluation-20261112-v1/`.
- Image/reference and local ID both recorded before workload:
  `csc-gateb-followup@sha256:8a988b3d505bd266ffff771338dc0512d2fc6b382b3d94d00fe431d68f230d54`.
  Two new finite disposable containers only, no network, read-only root,
  capabilities dropped, 0.25 CPU, memory/swap capped at 64 MiB, PID cap 16.
- Memory: one at-most-128-MiB touch attempt, victim OOM score 1000; actual
  memory.max=67,108,864, workload exit 137, oom_kill 0→1. A small supervisor
  stayed alive to retain cgroup counters. The Windows observer survived outside
  the workload container and read actual before/after events.
- PID: at most 24 child attempts; 14 children plus supervisor/exec reached cap
  16, errno 11/EAGAIN, pids.events max 0→2. Both criteria passed once.
- Both owned containers were removed and independently confirmed absent. No
  unrelated container/process was stopped. This is Docker process-quota evidence,
  not Kubernetes-row closure, hostile-code isolation or OOM-supervisor survival.

## E. Historical/exploratory evidence reused

- **O5 SUMO:** protocol `research/cycle7/o5/frozen-protocol.json`, SHA-256
  `32b778e06444708eb6abcda9039a290b87fbba2e318bafaf221c2ee0af2662d1`;
  raw `results/o5-sumo-evaluation-20261111T132947-f9fb82ac/`;
  analysis `results/o5-sumo-analysis-20261111T134030-32c9aaf7/`.
  Its recorded collection command is `python -m experiments.sumo_o5 evaluate
  --protocol research/cycle7/o5/frozen-protocol.json --output <fresh-output>` using
  its own copied source and isolated SUMO/TraCI 1.28.0 environment. 864 executions,
  six seed units, alternative MAE 2.029 versus stationary 3.841 vehicles,
  56/72 distinct ranked action sets (112/144 policy-indexed labels). Forecasts/
  calibration differ from persistence; this is not architecture-caused accuracy.
  Persistence predicts the same value for every action: its .222 ranking score
  and 2.947 regret reflect fixed first-action tie-breaking.
- **Post-hoc mirror analysis:** method `experiments/mirror_architecture_analysis.py`,
  raw-derived results `results/csc-mirror-posthoc-20261111-v1/`.
  Exact original method bytes were reconstructed and hash-verified separately at
  `results/csc-mirror-source-20261111-v1/` after a passed-input-status guard was
  added to the working script. No old results were changed. Command:
  `python -m experiments.mirror_architecture_analysis --source results/o5-sumo-evaluation-20261111T132947-f9fb82ac --output <fresh-output>`.
  Across 144 windows/six seed clusters, mirror error Pearson/Spearman with
  alternative MAE .563/.450, rank failure .078/.133, regret .168/.148. Rank/regret
  Spearman intervals cross zero. Context-only MAE score Pearson .537;
  24.7% of 720 condition-preserving seed permutations reach observed Spearman.
  Context controls use scenario/horizon/policy labels; some experimental scenario
  information is not an operational pre-decision feature. These are diagnostics,
  not prospective competitors or causal tests. No justified held-out chronological
  reliability study was completed; same-window errors must not become trust inputs.
- **Cold/warm and K:** immutable Cycle 5 archive
  `results/cycle5-async/local-20261006-v1/`, analysis SHA-256
  `f0062d8f4b2acf02ca95f2b4bf33e51c0fefde9031889eff32a0d0119bc17d14`,
  checked against `series_manifest.json`. Three normal-load seed pairs yield
  median warm-minus-cold completeness +1.000 at K=1, +.99444 at K=2.
  Existing `warm_cold_paired_effects` were deterministically reduced; no passing
  campaign rerun. This remains older traffic-source evidence, not current cloud
  cold/warm performance or a new exhaustive factorial.
- **Cycle 6:** `results/cycle6-gate-a/local-20261007-v3/` and
  `research/cycle6/tables/gate_a_verification_replay.json` retain 65,207 verified
  branch replays, zero mismatches. Warm-K2 normal/delay120/delay400 medians from
  raw summaries are .962222/.002222/0. The old 10,000 identity was preflight
  blocked and closed; its protocol forbids reuse. Its Windows available-memory
  measurement, not a Docker quota observation, caused that block.
- **Earlier deployment:** O4 raw at `results/o4-prerequisites-20261111T123223-abdc904b/`;
  separate Gate B transport follow-up at
  `results/gateb-followup-20261111T094758Z-5d8f70e4/`. Redis/NATS authorization,
  selected network and CPU rows passed; memory observation was inconclusive and
  PID enforcement was not tested there. Do not replace those outcomes with the
  new smaller Docker quota probes. No old passing deployment test was rerun.

## F. Generality and novelty assessment

What transfers: immutable anchor binding, branch identity/provenance, process
transport/reset, physical queue bounds, deadline/loss lifecycle, utility admission,
single production authority and durable evidence contracts. Domain-specific work
remains state/event/action codecs, policy, dynamics, metric meaning, utility,
reference methodology and live-environment boundary code.

The measured source has 984 nonblank lines in common lifecycle/authority modules,
1,303 in mixed coordination/registry/traffic-hook modules, 182 in the cloud adapter
and 330 in traffic models/SUMO adapter. The detailed report gives per-file hashes
and counts. This is descriptive reuse, not a development-effort experiment or
proof that a third arbitrary domain needs no core changes. Both new domains are
queueing-related, action IDs are discrete and the new cloud seam is local/async.

Closest verified sources (captures/hashes in
[CSC_PRIOR_SOURCE_MANIFEST.json](CSC_PRIOR_SOURCE_MANIFEST.json)):

| Source | Mechanism and implication |
|---|---|
| [Diffy](https://github.com/twitter-archive/diffy) | Candidate plus duplicate known-good services identify response noise; duplicate/mirror evaluation alone is not novel |
| [Production-driven patch generation](https://doi.org/10.1109/ICSE-NIER.2017.8), expanded [Itzal author preprint](https://arxiv.org/abs/1609.06848) | Production request shadowing, sandboxed repair/regression and read-only state; metadata verified, mechanism read in expanded preprint |
| [Simplex technical report](https://sei.cmu.edu/library/an-architectural-description-of-the-simplex-architecture/) | Dependable safety controller and transfer of control; CSC supplies no comparable control-safety theorem |
| [SelectiveNet, ICML/PMLR](https://proceedings.mlr.press/v97/geifman19a.html) | Joint prediction/rejection learning; CSC mirror gaps are not a validated reject option |
| [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) | Tail-tolerant/redundant execution and utilization tradeoffs; author-hosted publication abstract verified |
| [CausalSim author preprint](https://arxiv.org/abs/2201.01811) | Causal treatment of intervention-dependent trace bias; CSC's exogenous replay assumption does not solve that identification problem |
| [Before Agents Act preprint](https://arxiv.org/abs/2609.34376) | Evidence witness selection/scheduling under freshness, deadline/diversity/resource constraints; read indexed full-text passages, no peer-review status claimed |

This targeted prior-art work is not an exhaustive priority proof. The available
Firecrawl CLI was used because Firecrawl MCP was unavailable. No new service or
integration was installed. The demonstrated group-admission advantage is ordinary
mechanism value; it does not by itself establish a publishable new architecture.

## G. Manuscript and final artifacts

Canonical [main.tex](../cycle7/paper/main.tex), [references.bib](../cycle7/paper/references.bib),
[cross_domain_results.tex](../cycle7/paper/cross_domain_results.tex),
[main.pdf](../cycle7/paper/main.pdf). No duplicate paper was created.

Changes include architecture-first framing, the actual two-domain study, negative
scheduler/sustained findings, post-hoc mirror controls, offered-load/capacity
arithmetic, persistence tie-breaking, primary prior work, explicit threat model,
limited deployment/generality claims and the INCONCLUSIVE conclusion. Historical
table/figure values remain. New table/plot values come from immutable analyses.
AI attribution/named authors remain; no new Humanize pass was used.

Final pinned cached Tectonic build: `results/csc-paper-build-20261112-v2/`.
Final visual/font/reference inspection: `results/csc-paper-inspection-20261112-v2/`.
11 pages; 31 cited references; all 16 fonts embedded; no Type 3 font, overfull box
or unresolved reference. All pages were scanned as rendered contact sheets and
changed methods/results/tables/references examined at full page size. PDF SHA-256:
`479dbf40e98a4dab8d1994f47a46b27487ee59ef4721684daf874e38d1be7094`.
Build v1 is preserved; v2 clarified acronym/utility definitions without changing data.
[REVISION_NOTES.md](../cycle7/paper/REVISION_NOTES.md) records numerical additions
and the bootstrap-order/roundoff distinction. No submission, venue selection,
author approval or conference readiness is asserted.

[CSC_CAMPAIGN_EVIDENCE.json](CSC_CAMPAIGN_EVIDENCE.json) indexes final hashes.

## H. Minimal reproduction guide

Commands below are instructions for an independent reviewer, not permission to
overwrite/retry an existing identity. Use fresh output paths. No experiment should
run below 2 GiB available physical memory/disk. Review can use existing artifacts
without rerunning measurements. Local runtime needs Python >=3.11 and standard
library only; measured Python was 3.14.7. Plotting used Matplotlib 3.11.1; PDF
inspection used pypdf 6.16.2, Pillow 12.3.0 and isolated pypdfium2 5.15.2.
Install optional pinned tools only in a separate environment if missing.

From repository root, targeted current-code correctness checks:

```powershell
python -m unittest tests.test_worker_reservation.WorkerReservationTests tests.test_domains.DomainTests tests.test_scheduler_discrimination.SchedulerDiscriminationTests -q
```

Execute tiny actual examples of both software domains, not a confirmatory study:

```powershell
@'
from pathlib import Path
from csc.contracts import Config
from csc.runner import run
from experiments.architecture_study import preflight
preflight(Path('.'))
for domain in ('traffic-j1-v1', 'cloud-replicas-v1'):
    run(Config(domain_id=domain, execution_mode='asynchronous', worker_mode='warm',
               duration_epochs=3, warmup_epochs=0), 'results/NEW-DOMAIN-CHECK', domain)
'@ | python -
```

**Measured-source reproduction must enter the copied package.** Current
`csc/branches.py` contains the later reservation correction; current-root collection
against the old freeze must fail its source guard rather than mix versions.

```powershell
$cscFrozenRoot = (Resolve-Path results/csc-architecture-freeze-20261112-v3).Path
$cscReproOutput = Join-Path (Get-Location) 'results/NEW-COMPARATIVE-REPRO'
Push-Location "$cscFrozenRoot/source"
try {
  python -m experiments.architecture_study collect --frozen $cscFrozenRoot --output $cscReproOutput
} finally { Pop-Location }
```

Regenerate deterministic analyses/table/plot into unused paths:

```powershell
python -m experiments.architecture_study analyze --source results/csc-architecture-evaluation-20261112-v3 --output results/NEW-BASE-ANALYSIS
python -m experiments.architecture_report --source results/csc-architecture-evaluation-20261112-v3 --output results/NEW-DETAIL-ANALYSIS
python -m experiments.architecture_exact_contrasts --source results/NEW-DETAIL-ANALYSIS --output results/NEW-EXACT-CONTRASTS
```

Verify any sealed new archive without running models:

```powershell
@'
import json, hashlib
from pathlib import Path
root = Path('results/csc-architecture-evaluation-20261112-v3')
manifest = json.loads((root/'archive.json').read_text())
assert all(hashlib.sha256((root/name).read_bytes()).hexdigest() == value
           for name,value in manifest['sha256'].items())
print('VERIFIED')
'@ | python -
```

For source-aware sustained replay, run `python -m experiments.replay` from the
copied v3 `source/` directory, giving the absolute path to
`results/csc-sustained-evaluation-20261112-v1/continuous-94729`. The recorded
successful verifier command/cwd is in `results/csc-sustained-replay-20261112-v1/command.json`.

The sustained/quota collection commands are recorded above; they are not needed
to verify existing evidence and must not reuse their current output identities.
An independently authorized corrected-source sustained study would need a new
source/config/protocol identity; none is claimed here.

Compile the canonical manuscript into a fresh build directory:

```powershell
python research/cycle7/paper/build.py --engine C:/Users/Adish/AppData/Local/csc-tex-tools/tectonic-0.17.0/tectonic.exe --output results/NEW-PAPER-BUILD
```

Compiler SHA-256 is locked in `build-engine.json`; the command uses cached
resources only and rejects altered compilers. Restoring a missing cache is a
separate setup action; no global TeX installation is required. No script submits.

## I. Unresolved limits and adversarial review questions

### Scientific blockers / unsupported claims

- **High:** no demonstrated distinctive CSC contribution over prior mechanisms.
  The favorable scheduler is a conventional comparator. Do not upgrade integration
  success into architectural novelty or a selective-venue competitiveness claim.
- **High:** no valid prospective held-out mirror reliability study; diagnostic
  same-window errors/context labels cannot be deployed as trust features.
- **High:** sustained completeness was 80.15% with 275 generic failures and
  positive memory trends. Corrected-source sustained availability is unmeasured;
  the error archive cannot identify every root cause.
- **High:** two first-party queueing-related software domains, realized replay,
  mixed traffic hooks and no development-effort comparator. No physical cloud
  scaling, physical traffic causal validity or independent-host environment.
- **High:** first-party local process authority assumptions and selected broker/
  container controls are not arbitrary hostile-code/whole-host containment. No
  TLS, HA/durable exactly-once, real-time safety or automatic policy promotion.
- **Moderate:** six seed units, short 30-epoch runs, uncontrolled single-host timing,
  cellwise intervals, nonexhaustive operating cells and proxy compute accounting.
  Equal/slightly different means do not demonstrate equivalence.

### Engineering scope / optional improvements

- Item-based whole-set admission does not claim a transaction across all byte/
  transport failure constraints. Missing work still stays in denominators.
- Inspect the warm session's monotonic epoch guard when considering more general
  out-of-order EDF workloads. The short measured campaign recorded zero failures;
  general EDF/adapter semantics are not universally validated by those cells.
- Cloud synchronous/remote-broker transfer, arbitrary adapter plugins and current
  cloud cold/warm performance are not established. Existing local cold/warm tests
  demonstrate first-party estimate equivalence, not deployment cost.
- Test-fixture discovery imports duplicate correctness cases; no inference uses
  these execution counts as independent scientific replication.
- Availability statement, authors' approval and current venue AI/anonymity/page
  policy remain publication decisions, not automated submission gates passed.

### Questions Claude must answer independently

1. Is CSC a new architecture or an integration/evaluation framework?
2. What is its strongest actual contribution after these measurements?
3. Is that contribution absent from, or meaningfully different from, closest prior art?
4. Does the implementation generalize beyond these two queueing-related domains?
5. Do the experiments isolate execution mechanisms from predictor quality?
6. Are requested sets, deadline patterns, producer order, capacity and cost matched fairly?
7. Does mirror information have any demonstrated incremental prospective value?
8. Does evidence-aware scheduling outperform conventional alternatives, or does a
   conventional group policy merely outperform CSC's default?
9. Are the seed units, bootstrap endpoints, repeated policy labels, multiplicity,
   context controls and source/version boundaries defensible?
10. Are resource/containment claims limited to actual observed mechanisms?
11. Does the paper overstate reuse, causal validity, reliability, novelty or deployment?
12. Is the paper competitive for a selective IEEE systems venue, including originality
    and truthful AI disclosure, rather than formatting alone?
13. Is INCONCLUSIVE justified, or do the negative comparative results support STOP?
    Would any narrower PIVOT have a defensible contribution beyond known group admission?

Please challenge Codex's conclusions, including favorable ones. Separate source
correctness, local tests, measured execution, simulated reference validity,
deployment enforcement and research novelty. Preserve unfavorable evidence.

**Campaign ends with this handoff. No additional implementation or experiment
was initiated after creating it.**
