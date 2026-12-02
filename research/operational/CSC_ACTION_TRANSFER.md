# Decision v2: action-transfer advice

Status: implementation in progress, 2026-11-12. This user-authorized pivot starts
a new campaign after the previous handoff; all prior archives/handoff remain
unchanged. Decision D and blocked automatic learning/policy promotion remain.
Question: under which action-transfer assumptions can calibrated uncertainty
support advice about unexecuted actions? No positive method result is claimed.

## Targeted prior-art check

Timeboxed discovery used the existing primary-source captures plus Firecrawl
Research paper records/full-text passages. New captures are the `action_transfer_*`
files beside this document. Search abstracts are discovery, not mechanism proof.
References below are authoritative author preprints unless a different source is
identified. This is not an exhaustive priority review.

| Closest work | Observations/labels and purpose | Advice, abstention, differential error | CSC implication |
|---|---|---|---|
| [Lei and Candes, counterfactual conformal inference](https://arxiv.org/abs/2006.06138) | Factual covariates/treatment/outcome; randomized propensity or ignorability/model assumptions; both potential outcomes unavailable | Counterfactual/ITE intervals; per-action coverage does not automatically cover adaptively selected advice | Production-only observations need identifying assumptions; no free transfer from one mirror |
| [Conformal Risk Control](https://arxiv.org/abs/2208.02814) | Labeled calibration losses, exchangeability and bounded monotone loss structure | Controls a specified expected loss, not arbitrary conditional harm among selected actions | State exact target/selection rule; a quantile is not a general safety theorem |
| [Prediction Sets for Counterfactual Decisions](https://arxiv.org/abs/2607.02206) | Counterfactual decisions with policy-coupled coverage; retrieved paper develops prediction-set-induced actions | Directly connects uncertainty sets, action choice and utility certificates | Very close theoretical overlap; do not claim generic calibrated advice as new |
| [SelectiveNet, official ICML proceedings](https://proceedings.mlr.press/v97/geifman19a.html) | Supervised prediction labels | Trained reject option/risk-coverage; not a causal identification mechanism for untaken actions | Strong selective-prediction comparison is required |
| [Disturbance-adaptive MPC](https://arxiv.org/abs/2503.24169) | Observed constraint violations; stochastic linear-system/disturbance structure | Average state-constraint violation control using invariance, rather than alternative-utility advice | CSC's empirical utility bound is not a robust-control invariant |
| [Simplex, SEI technical report](https://sei.cmu.edu/library/an-architectural-description-of-the-simplex-architecture/) | Trusted plant/safety-controller design | Runtime transfer to a dependable controller, not learned counterfactual labels | Authority isolation does not confer controller safety |
| [Decision Service](https://arxiv.org/abs/1606.03966) | Logged context/action/reward/selection propensity from randomized exploration | Evaluates/learns policies from partial feedback under stated assumptions | CSC does not randomize real production for exploration or inherit unbiased OPE |
| [CausalSim](https://arxiv.org/abs/2201.01811) | Randomized traces, latent-system/causal model assumptions | Counterfactual trace simulation accounts for action-dependent observations | Fixed intended demand must not be mistaken for fixed actual insertion |
| [Veritas](https://arxiv.org/abs/2208.12596) | Streaming traces and an inferred latent generative model | Counterfactual queries; retrieved mechanism does not establish CSC-style selective harm guarantees | Reference validity and identification precede advice quality |
| [Diffy](https://github.com/twitter-archive/diffy) | Duplicated requests/responses and known-good replicas | Regression/noise comparison, not differential utility calibration | Reuse shadow infrastructure; do not claim shadowing as novelty |

Provisional contribution: a systems implementation and empirical characterization
of production-action-to-alternative reliability transfer under controlled common
and action-specific misspecification. A new transfer theorem or superior selector
is **not** established. Policy-coupled uncertainty and supervised residual
calibration already have close precedents. The empirical observational constraint
(only production outcomes online; simulator labels offline) is central, not solved
by naming the output a certificate.

## Final publication campaign: novelty gate (2026-11-13)

Status: Phase A complete; **PARTIALLY DISTINCT**, empirical characterization only.
The final directive supersedes the prior proposed-method objective without changing
any frozen source, outcome, or Decision D restriction. Primary-source captures:
[final_publication_sources.json](final_publication_sources.json). Paper-index
passages were checked against proceedings/publisher identities; abstracts alone
were not used to establish the closest mechanisms.

| Existing work | Established mechanism | Assumptions | CSC overlap | Possible CSC addition | Evidence required |
|---|---|---|---|---|---|
| [SPIBB, ICML 2019](https://proceedings.mlr.press/v97/laroche19a.html), Sec. 2 | Fix baseline probabilities on poorly sampled state/action pairs; optimize elsewhere | Known baseline, logged transitions, finite-MDP/count concentration assumptions | Pessimism and fallback to production | None as a new fallback principle | Do not claim CSC's abstention rule is new safe policy improvement |
| [Conformal Off-Policy Prediction, AISTATS 2023](https://proceedings.mlr.press/v206/zhang23c.html), Secs. 3/5 | Pseudo-policy subsampling/weighting for individual off-policy outcome intervals; tests misspecification | Consistency, ignorability, positivity, independent samples | Calibrated outcomes for unexecuted actions | Temporal production-only monitoring under deliberately absent online exploration | Labels/support restrictions and chronological comparator parity |
| [Boyer et al., Statistics in Medicine 2025](https://doi.org/10.1002/sim.70287), Secs. 6/8 | IPW, outcome-loss and doubly robust counterfactual performance estimation; factual MSE reverses model ranking in experiment 1 | Identifiability, exchangeability/overlap and appropriate nuisance models | Factual validation can mislead alternative validation | A controlled systems-specific study of *past* factual residuals versus current differential errors | Generic failure is already established; need a quantitative conditional/temporal distinction |
| [CausalSim, NSDI 2023](https://www.usenix.org/conference/nsdi23/presentation/alomar), Secs. 2/3/6 | Separate policy-dependent observed traces from invariant latent conditions using RCT data; validate ABR and load balancing | RCT policy assignment and causal/latent structure | Action-dependent insertion and counterfactual reference validity | Audited timing and factual/differential-error monitoring experiment, not unbiased causal identification | Simulator-defined interventions and explicit absence of physical validity |
| [Veritas, SIGCOMM 2023](https://doi.org/10.1145/3603269.3604828) (2022 author preprint) | Domain-specific latent generative model for streaming interventions; emulator comparisons | Specified causal dynamics/latent bandwidth model | Counterfactual simulation from observed histories | Same narrow temporal evaluation question | Cannot claim to solve observational identification generally |
| [On-Policy Model Errors, ICLR 2022](https://openreview.net/pdf?id=81e1aeOt-sd), Secs. 3.2/3.3, App. B.5 | Observed transition plus modeled difference from factual to new state/action; on-policy error reduction | Replay trajectories; Lipschitz/policy-variance conditions for stated bounds | Production evidence plus modeled action transfer | Evaluate whether lagged utility residuals predict action-dependent *relative* utility error in a discontinuous intervention task | Strong direct overlap: no new general transfer principle or theorem |
| [SelectiveNet, ICML 2019](https://proceedings.mlr.press/v97/geifman19a.html); [Conformal Risk Control, ICLR 2024](https://arxiv.org/abs/2208.02814) | Learned risk/coverage rejection; labeled calibration risk control | Supervised losses and each method's sampling/loss assumptions | Selective advice and residual calibration | Empirical observational-constraint evaluation only | Match information and coverage; do not call empirical nonviolations safety |
| [Shao et al., NIST/WSC 2022](https://www.nist.gov/publications/credibility-consideration-digital-twins-manufacturing) | Fit-for-purpose verification, validation and UQ for decision-support twins | Declared context of use and credibility evidence | Auditable simulator validation | Operationalized differential-error audit in this case study | No claim that VVUQ or intervention validation is new |
| [Simplex, SEI report](https://sei.cmu.edu/library/an-architectural-description-of-the-simplex-architecture/); [Diffy](https://github.com/twitter-archive/diffy) | Trusted controller fallback; duplicated-request regression/noise comparison | Trusted control design; response comparability | Exclusive authority and shadow execution | Experimental substrate only | Runtime integrity is distinct from prediction validity |
| [Zheng and Jin, July 2026 preprint](https://arxiv.org/abs/2607.02206), Secs. 2/4/5 | Policy-coupled prediction-set coverage and utility certificates, action-conditional models | Logged action/outcome labels, support and calibration assumptions | Action selection from uncertainty sets | Not a new calibrated decision method | Closely related theory precludes generic certificate novelty claims |

Answers to the gate questions:

1. Unconditional factual-to-alternative transfer is not identified from one
   deterministic production action. Existing methods solve constrained versions
   using support, structural assumptions or additional labels; CSC has no escape
   from these requirements.
2. The general failure is already demonstrated by Boyer et al. and CausalSim;
   on-policy correction explicitly retains model-dependent off-policy errors.
3. No differentiated reliability algorithm is currently supported. A useful
   case-study characterization of chronological residual monitoring remains a
   candidate, not established novelty.
4. Narrowest claim: an auditable simulator-defined empirical examination of
   whether lagged factual error adds information about differential action error
   under declared model misspecification, with negative certificate evidence.
5. Strongest feasible comparator is a development-trained, action-aware
   differential-error estimator with the same permitted features, plus its
   context-only and mirror-augmented versions and a context-preserving placebo.
   SPIBB/COPP require different logged-support assumptions and must not be
   misrepresented as methods CSC outperformed.

This is a targeted priority check, not proof that no publication has examined the
same empirical setting. A new theorem, architectural firstness, superior method
and new generic evaluation framework are **not** claimed. The remaining gate is
whether a single controlled study yields a material, reproducible distinction;
otherwise the prescribed route is an honest artifact/student/workshop paper.

## Final hypothesis and contribution category (Phase C, fixed 2026-11-13)

Phase B is complete: [exploratory diagnosis](../../results/action-transfer-diagnosis-20261113-v2/diagnosis.md)
and its machine-readable report explain zero coverage without modifying a
certificate. Median positive test advantages are 1.339--1.504 vehicles, versus
median full bounds 8.726--16.447. There are 28--33 positive top predictions per
72 windows, including 7--11 harmful positive predictions. Every positive
candidate is blocked. All 72 evidence sets per condition are valid. Each full
calibration quantile is finite, rank 19/20; no arithmetic defect is demonstrated.
Selectors inherit the zero calibration-coverage target and threshold 1e101.
Opportunity scarcity is secondary: 29/72 beneficial windows limits strictly
beneficial recommendations, not total advice coverage. All horizons are 40 s;
the archive cannot estimate a horizon effect. Diagnosis identity v1 records a
source-copy tooling failure, v2 is complete; neither is new confirmatory evidence.

**One primary hypothesis H:** adding the most recent completed factual residual
to an action-aware, context-based predictor of absolute differential error
improves its held-out prediction MAE more under shared service-rate
misspecification than under transition-specific misspecification. The primary
contrast is the episode-paired difference of these incremental MAE improvements,
averaged across the two prespecified magnitudes. Positive direction is common
minus action-specific. Evaluate windows with a prior observation; all windows
remain in advisory denominators.

1. Target: e_p = predicted production utility - reference production utility;
   e_a likewise; e_Delta = e_a - e_p. Reliability target is |e_Delta|, not outcome MAE.
2. Possible transfer requires persistent model-error structure, relevant past
   contexts and action support in offline simulator labels. No production labels
   for alternatives are assumed online.
3. Failure mechanism: changing phase has dynamics absent under keep-phase
   production; factual accuracy may omit these errors. Common-mode errors can
   cancel in e_Delta, so even large factual error need not imply large relative error.
4. Competing explanation: context/action features already explain errors; a
   lagged factual residual adds noise or a placebo performs equally well.
5. Observe anchored context, predictions, prior completed production residual;
   use current alternative references only as offline labels/evaluation targets.
6. Support requires the preregistered practical positive contrast and an
   episode-clustered interval above zero, with factor manipulation checks passed.
7. A nonpositive or imprecise contrast does not support H; a precise reversed
   contrast contradicts its direction. Failure of factor checks blocks the
   confirmatory experiment rather than prompting another regime search.
8. Either outcome supports only the declared simulator case study. Generic
   impossibility, new causal identification and positive advice guarantees are
   excluded. Null results must not be called equivalence.

**Contribution category frozen: new empirical characterization candidate.**
No new reliability algorithm, theorem or generic evaluation-method novelty is
claimed. The final paper route is an empirical/artifact/student/workshop track
if the temporal characterization lacks sufficient distinction or precision.
There will be one bounded development validation of fixed candidate factors,
then at most one frozen confirmation, with no test-driven redesign or new pivot.

### Final executable protocol and development gate

The sole confirmatory identity is
`results/factual-transfer-final-evaluation-20261113-v1/`, bound to
`results/factual-transfer-final-freeze-20261113-v2/frozen.json`, SHA-256
`0dbaf10ffe47742d07763afc507a5e6cdf9dd51624d52394a59e0070a70cc5d2`.
The uncollected v1 freeze was superseded before execution to finish the placebo
and reporting source; no scientific setting or criterion changed.

The protocol fixes 16 train/20 calibration/32 test/32 shift independent seeds
813000--816031 in separate blocks. There are three H40 windows, five legal
actions, four paired model settings, two workers and serial pools. Expected
counts are 300 windows, 6,000 model branches, 1,500 references and 300 factual
replays. Model perturbations are (rate, transition credit): common low (.75,1),
common high (.5,1), action low (1,.5), action high (1,0), relative to a declared
analytical (1,1) baseline. These are not known offsets from true physical
parameters. Shared-rate perturbations interact with queues, so common does not
mean an identical additive utility error on all actions. Transition-credit
changes can compensate other aggregate-model errors; a larger deviation from
the declared baseline need not monotonically increase error in every stratum.

Sampling fixes half of episodes to KEEP and half to queue-responsive production,
without checking realized opportunities. The equal-weight mixture is the target;
stratum-specific results are required. Shift doubles intended departure rates
after warmup. Only completed past production residuals enter the online feature
projection. Current references supply offline labels/evaluation, never current
features. Placebo residuals are permuted within production action, signal phase
and total-queue/30 bins of completed development observations, then sampled from
that pre-existing pool. It preserves coarse context, not its full joint law.

The development batch `results/factual-transfer-development-20261113-v1/` used
eight independent seeds 812000--812007 (24 windows) and passed its fixed factor
gate: common factual MAE increased 1.908698 vehicles and action differential MAE
increased .793451. KEEP predictions were identical across transition settings;
alternatives differed. Verification checked 751 artifacts, 480 worker branches,
120 references and 24 factual replays. Minimum physical memory was
2,712,690,688 bytes. Development analysis is
`results/factual-transfer-development-analysis-20261113-v1/`.

The outer leave-one-episode-out development proxy was -.031425 vehicles with
SD .200879; it does not support H. The n32 approximate paired-normal 80% detectable
effect is .099430 vehicles. The primary practical threshold remains .25 vehicles,
fixed before development and unchanged. The primary interval is the fixed 5,000
whole-episode paired percentile bootstrap; all model conditions/windows remain
paired. Secondary comparisons, associations, risk curves and shift are labeled
descriptive. A nonsignificant contrast will not establish equivalence.

Resource stops preserve the 2GiB physical-memory/disk floor and additional
384 MiB startup reserve; no unrelated process is terminated. Failed or partial
collection cannot confirm H. No confirmatory replacement seed or favorable
regime search is permitted. The existing certificate's alpha .1, episode-max
bound, abstention semantics and non-actuation boundary are unchanged.

## Smallest coherent certificate specification

For each alternative, predicted advantage is predicted alternative utility minus
predicted production-action utility (the mirror prediction, not the eventual
realized production outcome). The calibration target is optimistic differential
error: predicted advantage minus simulator-reference advantage.

The first baseline is a one-sided held-out quantile. To protect selection across
actions/windows, one possible calibration score per independent episode is the
maximum optimistic differential residual across its declared actions/windows.
Use the finite-sample rank ceil((n+1)(1-alpha)); if this exceeds n, there is no
finite certificate and advice must abstain. A nonnegative bound avoids treating
negative calibration quantiles as evidence of benefit without extra justification.
Any scale/action-distance model must be fitted on training data only and frozen
before calibration. This is a simultaneous episode-level calibration target under
exchangeability of the declared independent episodes, not conditional per-advice
harm control or distribution-shift/deployment validity. A max-over-episode bound
may yield low coverage; that is a possible negative result, not a reason to tune
against held-out tests. No bound updates from production-only residuals are
justified unless an action-transfer model is separately validated.

The domain-neutral gate will bind anchor, model/utility/calibrator versions,
production/candidate action set, timestamps and evidence validity. It returns
ADVISE only for a positive lower advantage; otherwise ABSTAIN/keep production,
with reasons. It has no actuator reference or production-write API.

| Feature | Decision-time rule |
|---|---|
| Current anchored aggregate state/phase age/current insertion backlog | Allowed, observed by capture time |
| Candidate legal plans, action distance and model predictions | Allowed, computed from that anchor |
| Past completed outcomes/mirror residuals | Allowed only with completion time strictly before the advice time |
| Frozen training/calibration parameters | Allowed with split/source identity |
| Current realized production outcome/current mirror residual | Forbidden |
| Alternative intervention references and future departure plan | Forbidden in online payload |
| Experiment mechanism/severity/scenario labels | Offline analysis only, not online features |

## G0 contract and implementation boundary

Extend the existing SUMO helpers, not the runtime architecture. The new traffic
contract uses KEEP, SWITCH_NOW and SWITCH_AFTER_5/10/15 over a 40-second window.
All respect five-second minimum green, three yellow seconds and one all-red
second. After the single specified switch, hold the target phase for the rest
of the window; no multistep policy optimization. Ineligible early-green anchors
must reject illegal actions rather than silently coalesce them.

Save full SUMO state/RNG at 340 decimal places, bind the immutable route/network
and snapshot hashes, and fully reload between interventions. Require exact
same-action vehicle/signal/trajectory equality, including a fresh-process check.
Track global vehicle identities/positions/speeds/lanes, queues, lane occupancy,
signal timing, actual insertions, destination arrivals and pending insertion IDs.
Intended departure times/routes are fixed; actual insertions/backlog are
endogenous and are recorded and included in the reference utility.

Reference utility is negative mean(incoming halted vehicles + pending insertions)
over the intervention window; report delay/throughput separately. References are
simulator-defined and conditional on saved state, demand, RNG, horizon and this
continuation policy. Do not call them physical counterfactual truth.

G0 uses a small deterministic/stochastic replay matrix, including a saturated
insertion fixture. It must verify distinct legal schedules and actual outcome
effects, conservation/backlog accounting, repeat restoration and failed/tampered
input rejection. It is an engineering validity gate, not method evaluation.
No G1 dataset, calibrated performance claim, new manuscript narrative or sustained
study follows until G0 is genuinely valid. Current implementation/results and
the next executable action are recorded in the canonical research status.

### Native phase-clock limitation and deterministic protocol correction

The first real gate, `results/action-transfer-g0-20261112-v1`, failed: at time
100, native `getSpentDuration()` changed from 16 to 100 after full reload.
All other compared initial fields matched. SUMO 1.28.0's
[loadState source](https://github.com/eclipse-sumo/sumo/blob/v1_28_0/src/microsim/traffic_lights/MSTrafficLightLogic.cpp)
restores remaining switch time and link-state timing but does not restore the
phase definition's `myLastSwitch` queried by `getSpentDuration()`. The
[static-controller source](https://github.com/eclipse-sumo/sumo/blob/v1_28_0/src/microsim/traffic_lights/MSSimpleTrafficLightLogic.cpp)
shows that changing `offset` does not repair this counter. Source captures are
stored beside this document as `sumo128-*.cpp.txt`.

The corrected reference contract explicitly excludes this non-restored native
diagnostic from equality. It records that diagnostic separately. For these
six static phases, the nominal duration and every externally scheduled phase
duration are exactly 100,000 seconds. The controller clock is therefore
`time - (next_switch - 100000)`, checked for integral, legal values and compared
exactly on restoration and every rollout step. Different controller types or
duration overrides are rejected. Initial vehicle kinematics/identities, signal,
program, phase, next-switch deadline and the complete measured future trajectory
must still agree exactly; no floating tolerance or rounding is introduced.
This is a declared deterministic comparison protocol, not a claim that every
SUMO API getter reproduces. The failed identity remains immutable.

The second gate `results/action-transfer-g0-20261112-v2` passed the first
moderate case but stopped on the saturated case: the native pending-emits cache
was empty immediately after reload, while the XML contained all 243 pending
vehicles. Initial pending identity is now reconstructed independently from
snapshot vehicles whose scheduled departure precedes snapshot time and which
are absent from active lane inventories. This must exactly equal the original
native pending list before any rollout. This rule applies only to explicit timed
vehicle departures with no stops, persons, flow generators or manual removals.
The raw native cache is retained as a diagnostic; every subsequent simulation
step uses the actual native pending list and must satisfy exact conservation and
same-action trace equality. No rollout observations are synthesized from the
expected trace. The two failed result identities are preserved.

The third gate `results/action-transfer-g0-20261112-v3` passed all four sigma=0
fixtures, including saturated insertion, but failed initial stochastic restoration
on tiny speeds/accelerations: e.g. 0.0015689534303812852 became
0.00156895343038129. SUMO's precision option controls decimal places, not
significant digits. The successor uses 340 decimal places, sufficient to preserve
binary64 significant digits even near the smallest subnormal exponent. This
changes serialization, not comparison tolerance; all equality checks remain exact.
The failed stochastic evidence is retained and is not an advisory result.

## Implemented certificate and development evidence

`csc/advice.py` implements the strict online payload, one-sided episode-max
calibration, optional training-derived positive error scales, and advice only
when a predicted advantage strictly clears its bound. The scale/model/utility
identities are source-bound. `admitted_evidence` projects validated existing
worker results; invalid, missing or expired evidence abstains. The gate has no
actuator handle. Mirror history is not used directly by the quantile gate;
a declared trained scale may use strictly previous completed-window residuals.
The unit-scale formulation remains a baseline. Labels for alternative actions
are supplied offline by simulator intervention episodes, not production-only
observations. This does not solve causal identification from partial feedback.

The analytical SUMO adapter now runs through the existing BranchManager/worker
entrypoint using anchored past insertion rates only. Its aggregate queue model
splits the captured total pending backlog equally by direction; that is a model
assumption, not observed direction-specific demand. Common-mode misspecification
changes aggregate green service from 1 to 1.15/1.5 vehicles per second. Action-
specific misspecification credits .5/1.0 of target-green service during modeled
yellow/all-red. Authoritative signal plans always obey actual yellow/all-red
constraints. This deliberately incorrect model assumption affects switches and
can be invisible to a KEEP mirror; it does not mechanically favor any selector.

Pilot v1 stopped after one episode because its harness reused warm sessions
across experiment IDs; those sessions correctly reject foreign experiments.
The fix scopes worker pools per episode, preserving that guard. Pilot v2 and
its source freeze are immutable at `results/action-transfer-pilot-20261112-v2/`
and `results/action-transfer-pilot-freeze-20261112-v2/`. Six independent episodes
completed 18 windows, 360 model branches and 90 offline reference interventions;
every production-action replay matched. Development analysis is at
`results/action-transfer-pilot-analysis-20261112-v1/`. Its episode differential-
error proxy SD is 1.36–1.57; this is not a paired-selector power estimate or
evidence of certificate effectiveness.

## Main frozen-study method

The executable contract is generated by
`python -m experiments.action_transfer_study freeze --output <new-freeze>`.
The immutable JSON includes exact source/package/binary identities, G0/pilot
bindings, seeds, resource limits, outcomes, exclusions and statistical rules.
Use the pinned isolated SUMO 1.28.0 interpreter to freeze/collect.

The finite design has 12 training, 20 calibration, 24 later test and 24 shifted
episodes, with disjoint seed blocks and three sequential windows per episode.
Each episode has its own intended Bernoulli departure plan; the shifted cohort
doubles future intended departure rates after warmup. This label is never an
online feature. All four model-error configurations share the same five legal
actions, anchors, physical reference trajectories and utility. Model predictions
are collected through two concurrent bounded workers, before current references. The
same single production action is committed independently of all advice.

Every selector shares a k=5 learned per-action residual correction fitted only
on training episodes. Model quality relative to the analytical baseline is
measured, not assumed. Error scales use leave-one-episode-out training residuals,
with k=5 and a .25 scale floor fixed before main collection. Full scales include
context/action distance/past mirror; ablations remove distance or mirror. Other
arms include a unit-scale quantile, mirror gate, context selector, utility margin,
ensemble disagreement, historical residual, a training-pool placebo mirror,
random abstention, full-coverage prediction and an unavailable oracle ceiling.

Calibration uses one maximum normalized optimistic residual per independent
episode over all actions/windows, alpha=.1, no test tuning. Chronological feature
replay exposes previous completed production outcomes only. The gate's timestamps
in offline evaluation represent this declared logical ordering; they are not
claims of physical real-time deployment. Actual raw collection timestamps and
worker resource/latency measurements are retained separately.

The primary contrast pairs whole test episodes and pools the four conditions
within seed. The strongest noncertificate comparator is selected on calibration
net utility with a calibration-only threshold targeting the full gate's
calibration coverage. Actual test coverage mismatch remains visible. Report
fixed calibration thresholds targeting .5/.8 and exact-count retrospective
risk–coverage diagnostics separately: batch score rankings are not available to
the online gate, and negative-bound candidates never become certified advice.
Whole-episode bootstrap resampling (5,000, fixed seed 1981) is used for the primary
contrast and re-ranked matched-50 diagnostics. No epoch-iid inference is allowed.

A positive method result requires the preregistered one-vehicle practical
improvement, a primary interval excluding zero, meaningful >=50% certificate
coverage, and supporting exact-count 50% diagnostics whose selected full
certificates are positive in every condition. This is a finite feasibility study:
24 independent test episodes do not establish equivalence or arbitrary-shift
validity. All failures and partial datasets remain; no confirmatory analysis
accepts a failed or incomplete collection. No threshold or model is retuned on
held-out test outcomes. Prior scheduling and sustained archives remain separate.

### Collection resource correction

The first main collection `results/action-transfer-evaluation-20261112-v1/`
stopped at 120.619 seconds after all 12 training episodes (36 windows). Available
physical memory reached 2,100,293,632 bytes, 47,190,016 below the unchanged 2-GiB
floor. No calibration or held-out episode completed, and no confirmatory analysis
is permitted from this partial archive. Its generic tree-termination receipt was
unconfirmed; a subsequent OS process query found no remaining SUMO or CSC worker/
collector processes. That receipt is not rewritten as success.

The successor changes resource handling only: one two-worker pool at a time,
serial model conditions, and a fresh process for each independent episode to
release interpreter/TraCI memory between episodes. It preserves action requests,
seeds, models, statistical objectives and deadlines. In addition to the unchanged
2-GiB runtime floor, startup requires a 384-MiB reserve. Owned process IDs and
controller resource counters are recorded. All old identities stay immutable;
the successor needs a new source freeze and resource-pilot validation before
main collection. No model tuning used held-out outcomes.

The resource-corrected pilot `results/action-transfer-pilot-20261112-v3/`
completed all six episodes in 81.291 seconds. Minimum available memory was
2,766,569,472 bytes; maximum sampled episode-controller RSS was 58,908,672 bytes.
Independent verification at `results/action-transfer-pilot-verification-20261112-v1/`
checked all 583 artifacts, 18 windows, 360 model branches, 90 reference rollouts
and 18 same-action replays without mismatch. This validates resource handling
for the pilot's finite workload only, not the full main study or indefinite use.

## Prior memory-stopped disposition

Status at the end of the blocked session: **INCONCLUSIVE / resource-blocked**,
not a negative method result. The completed user-authorized retry is below.
Resource-corrected freeze `results/action-transfer-freeze-20261112-v2/frozen.json`
has SHA-256 `3711e20765705cdb3f4c760b4b002bec4a18464ed03c80dab0e3ed173d4e5ffa`.
Its main collection `results/action-transfer-evaluation-20261112-v2/` stopped
at 206.266 seconds when available physical memory reached 2,135,425,024 bytes,
12,058,624 below 2 GiB. All owned processes exited; cleanup reported no errors.
Host memory fluctuated further after experiment exit, so no additional heavy
attempt is made in this session. No unrelated application or workload was killed.

Partial verification checked 1,347 artifacts, 45 windows, 900 model branches,
225 reference rollouts and 45 same-action replays without inconsistency. These
are 12 training and three calibration episodes; 195/240 planned windows remain
uncollected and no held-out or shifted episode completed. The partial archive
cannot estimate prospective method superiority, harm control or test coverage.
All failures, including the resource stops, remain in their own identities.

The domain-neutral certificate, legal interventions, timing/provenance checks,
controlled model variants, development-trained predictors/selectors and frozen
analysis implementation are implemented. Held-out evaluation, final demo,
pivot-specific manuscript/PDF and corrected-source sustained closure are not
complete. No positive novelty, counterfactual trust or promotion claim follows
from the software tests or replay gate.

Reproduction after stable readiness: use the pinned SUMO Python interpreter and
run the collector **from the freeze's copied source directory**, passing absolute
paths to the freeze and a new output identity. The live specification changes as
status is recorded; its immutable source copy does not. After successful complete
collection, run `experiments.action_transfer_verify` and the frozen
`experiments.action_transfer_analyze` against that new archive. Failed/partial
collections are rejected for confirmatory analysis. Do not rerun under a used
identity or weaken the floor. The current highest-value task is completion of
the held-out study, not another scheduling matrix or manuscript-polishing pass.

## Completed retry and scientific assessment

Status: collection, verification and frozen analysis **complete**. The user freed
RAM and authorized another attempt. The existing frozen v2 source was executed
without modification into `results/action-transfer-evaluation-20261112-v3/`.
Preflight available physical memory was 3,597,778,944 bytes; the complete run's
minimum was 3,216,277,504 bytes, above the unchanged 2-GiB floor. Duration was
1,268.425 seconds. All 80 episodes and 240 windows completed, including 24 test
and 24 shift episodes. No Docker, Kubernetes, Redis or NATS was needed or started.

Independent verification at `results/action-transfer-verification-20261112-v3/`
checked 6,800 artifacts, 4,800 model branches, 1,200 reference rollouts and 240
same-action replays. All 960 pool-cleanup records were complete with zero errors;
no SUMO or CSC worker/collector processes remained. Raw manifest SHA-256:
`d18a5f42afc58f6130e5cfadf29f02b4c5df7fafa67ec8565e22b94db2c3caec`.
Frozen analysis is `results/action-transfer-analysis-20261112-v1/`; its 37 listed
artifacts hash-verified. Earlier failed and partial identities remain untouched.

### Findings

The full certificate advised on **0/72 held-out test windows in every model
setting**, failing the 50% coverage criterion. Zero harm among all decisions is
due to abstention; harm per advised decision is undefined. The pooled primary
full-minus-calibration-selected-comparator utility contrast is -0.032986 vehicles,
with a paired whole-episode percentile-bootstrap 95% interval [-0.084635, 0].
This establishes neither positive benefit nor equivalence. The four conditions
share 24 independent test episodes; repeated windows and conditions do not
increase that independent sample count.

Under shift, only the larger shared-service-rate perturbation produced full
certificate advice: 3/72 windows, with one harmful recommendation. The other
three settings advised on none. Different coverage makes direct harm comparisons
with ablations unsuitable as evidence of incremental mirror value. The ordinary
unit-quantile gate advised on 1/72 test windows in three settings and 3/72 in the
fourth; it also failed meaningful coverage. Neither method earns a superiority
claim. The unachievable oracle is a ceiling, not an online comparator.

The exact-count retrospective 50% score-ranking diagnostic has full-minus-
comparator utility -0.842188 vehicles (whole-episode bootstrap 95% interval
[-1.203559, -0.481250]). It forces selection of negative-bound candidates and
does **not** describe the online certificate at 50% coverage. The observed gate
never issued those recommendations; this diagnostic cannot rescue or falsify a
deployed certificate-safety guarantee that was never claimed.

### Limits of the scientific conclusion

Only 29/72 test windows and 32/72 shift windows had a strictly beneficial
alternative; every other window's best alternative was strictly worse than
production. This follows directly from each immutable row's maximum alternative
reference utility minus production reference utility. Thus even an oracle could
not issue strictly beneficial advice at 50% coverage in this workload. The pilot
checked variance/resources but did not establish coverage feasibility before the
main design was fixed. The failed coverage criterion is a real prototype finding,
but cannot support a general impossibility claim about action-transfer methods.

The larger parameter perturbations also reduced analytical test MAE relative
to their smaller counterparts: the shared-rate settings yielded 2.988 versus
2.399 vehicles, and transition-credit settings 3.007 versus 2.701. These are
parameter magnitudes, not experimentally validated increasing error severity.
The learned predictors improve in-distribution MAE but have higher MAE than the
analytical predictors in every shifted setting. These results do not isolate a
universal common-mode/action-specific transfer law or establish a novel algorithm.

**Primary research verdict: INCONCLUSIVE for the general hypothesis. The positive
method claim is NOT SUPPORTED for this frozen prototype.** No held-out tuning,
replacement regimes or favorable reruns follow. Decision D, explicit simulation
provenance and blocked automatic policy promotion remain. The canonical paper,
final demonstration and corrected-source sustained measurement are still pending.
The next task is to update the existing manuscript with the verified negative
findings and the oracle-headroom limitation, not to optimize against the test set.

## Final campaign disposition and reproduction (2026-11-13)

**Scientific outcome D: insufficient novelty/evidence for a new reliability method
or original general failure characterization.** The completed certificate fails
its positive-method criterion. The temporal-transfer hypothesis is unconfirmed.
The final confirmation stopped at 717.150862 s: available physical memory
2,118,463,488 bytes, 29,020,160 below 2 GiB; disk remained87,415,693,312bytes free.
Startup had 2,915,069,952 bytes, above floor plus 384 MiB reserve. The independently
verified partial archive contains 148/300 windows, 2,960 model branches, 740
references and 148 exact factual replays, with 152 planned windows uncollected.
49 episodes completed fully; one further episode has one complete window.
No partial held-out effects are estimated and no test outcomes guided tuning.
Owned-tree cleanup reported zero errors; an OS query found no remaining study
collector/worker processes. The unmodified partial manifest hashes to
`8d1b5f478d0367ac774d4f5e5a139c1324c7b8bc2244a7057de492638360a960`.
No further confirmatory retry is part of this closure; the memory transient has
not been corrected by a study-specific mechanism. Subsequent free RAM does not
turn this partial archive into a completed experiment.

The supported publication route is an empirical/artifact/student/workshop case
study. Generic factual/counterfactual validation failure is already prior art.
A six-page canonical IEEE draft reports the completed negative result, its
exploratory diagnosis, development factor checks and missing confirmation.
The verified conference/AI-policy shortlist is in the paper's REVISION_NOTES.md.
Author approval, venue/template/anonymity compliance and public artifact release
remain distinct from successful local compilation.

### Minimal reproduction commands

Use Python 3.14.7. The simulation environment pins eclipse-sumo/traci/sumolib/
sumo-data to 1.28.0 (`research/cycle7/o5/requirements.txt`). Plotting uses the
already installed matplotlib 3.11.1. Keep the host 2 GiB floor and 384 MiB startup
reserve. No Docker, Kubernetes, Redis or NATS is required. A different platform
or package/binary identity is rejected by the frozen collector; it requires a
separately identified environment study, not a relabeled exact reproduction.

Run these from the repository root for inexpensive source/analysis checks:

```powershell
python -m unittest tests.test_factual_transfer tests.test_action_transfer_diagnose tests.test_action_transfer_models tests.test_sumo_interventions tests.test_sumo_advice_runtime tests.test_worker_reservation
python -m experiments.action_transfer_diagnose --raw results/action-transfer-evaluation-20261112-v3 --analysis results/action-transfer-analysis-20261112-v1 --output results/NEW-DIAGNOSIS
```

The diagnostic checks its input hashes; the separate existing verification
receipts define complete raw integrity scope. Frozen simulation/source verification
must run with the matching CSC source copy, not whatever live code happens to
be present. The following is a reproduction recipe, **not an instruction to
rerun the closed final attempt**:

```powershell
Set-Location results/factual-transfer-final-freeze-20261113-v2/source
& C:/Users/Adish/AppData/Local/csc-sumo-o5-1.28.0/Scripts/python.exe -m experiments.factual_transfer_study collect --frozen C:/Users/Adish/HelloCode/CC_CP/results/factual-transfer-final-freeze-20261113-v2 --output C:/Users/Adish/HelloCode/CC_CP/results/NEW-IDENTITY
```

From that same matching source, run `experiments.action_transfer_verify` with
absolute `--raw` and fresh `--output` paths. A partial result remains
PARTIAL_NOT_CONFIRMATORY. `experiments.factual_transfer_analyze` refuses failed
collection; never pass the partial final attempt as confirmatory input. Completed
study analysis can instead be regenerated using the unchanged earlier
`results/action-transfer-freeze-20261112-v2/source/experiments/action_transfer_analyze.py`
from that source working directory and a fresh analysis identity.

Regenerate only the actual published-in-draft evidence from the repository root:

```powershell
python -m experiments.factual_transfer_publication --diagnosis results/action-transfer-diagnosis-20261113-v2 --old-analysis results/action-transfer-analysis-20261112-v1 --development results/factual-transfer-development-analysis-20261113-v1 --partial-verification results/factual-transfer-final-partial-verification-20261113-v1 --output results/NEW-PAPER-EXPORT
python research/cycle7/paper/build.py --engine C:/Users/Adish/AppData/Local/csc-tex-tools/tectonic-0.17.0/tectonic.exe --output results/NEW-PAPER-BUILD
```

Paper export without `--paper` writes a fresh artifact only. The canonical source
already contains the generated assets. The compiler is hash-pinned, offline and
uses its existing cached bundle. All outputs reject identity reuse. No automatic
commit, push, publication or policy promotion occurred.

### Final technical and manuscript closure

The separately frozen corrected-source sustained condition is at
`results/csc-sustained-corrected-freeze-20261113-v1/`; its attempted execution is
`results/csc-sustained-corrected-evaluation-20261113-v1/`. Preflight available
memory was 2,330,169,344 bytes versus 2,550,136,832 required (2GiB plus384MiB).
The 219,967,488-byte deficit blocked startup; zero workload epochs ran. Host
memory recovered and fell again during the session; no unrelated application
was stopped and no safety limit was lowered. The original sustained result is
unchanged and is not corrected-source performance.

The final canonical PDF is six pages, SHA-256 `ffc13aecbdba13cb0f66847fc68c125fb444ad8f1ca1899442cac763dab15766`. Build-v5 and
inspection-v2 are preserved; all six rendered pages were reviewed, all15 fonts
are embedded, and no Type3 fonts, unresolved references or overfull boxes were
found. One harmless underfull paragraph remains. Export-v2 corrects the
normalized-quantile caption to dimensionless; all numeric values match export-v1.
Eighteen targeted integration checks pass. No repository-wide regression was
repeated, and these checks do not substitute for the missing confirmation.

The final local reproducibility map is
`results/factual-transfer-reproducibility-20261113-v2/`. It supplies an unchanged
existing test fixture omitted from the final freeze's optional copied test
imports, with its earlier frozen hash; no simulation/analysis source is altered.
The canonical status and manuscript carry Outcome D. Human scientific/authorship
review, a venue/track choice, format/anonymity, release license and
attendance/funding decisions remain before any publication attempt.
