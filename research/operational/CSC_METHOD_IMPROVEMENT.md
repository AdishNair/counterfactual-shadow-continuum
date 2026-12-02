# CSC prediction and advisory reliability

**Status.** Implemented and locally tested. The frozen 24-episode SUMO evaluation is complete and verified. It supports a ranking improvement within the tested simulator contract. Decision D and the production authority and promotion boundaries remain in force.

## Independent evaluation

The frozen regime-balanced predictor reduced top-action regret by **0.549 vehicles per window** versus the original aggregate residual model (95% paired, regime-stratified episode-bootstrap interval 0.264 to 0.853). The 24 disjoint episodes included 12 ordinary-demand and 12 shifted episodes, each with three windows. Archive verification covered 72 exact production replays, 360 reference rollouts, 360 baseline branches, and 1,737 hashes. [Frozen protocol](../../results/csc-regime-residual-freeze-20261118-v1/frozen.json) · [Verification](../../results/csc-regime-residual-verification-20261118-v2/verification.json) · [Independent analysis](../../results/csc-regime-residual-analysis-20261118-v2/report.json)

| Fresh-cohort metric | Ordinary baseline | Ordinary candidate | Shift baseline | Shift candidate |
|---|---:|---:|---:|---:|
| Outcome MAE, vehicles | 2.19 | 2.39 | 7.01 | 3.17 |
| Differential MAE, vehicles | 2.33 | 1.82 | 3.21 | 1.84 |
| Pairwise accuracy | 88.6% | 92.5% | 81.1% | 91.9% |
| Top-action regret, vehicles | 0.590 | 0.302 | 1.028 | 0.219 |
| Beneficial sign recall | 69.0% | 76.2% | 90.2% | 58.5% |
| Harmful sign recall | 92.2% | 94.1% | 68.0% | 99.0% |

The frozen fixed-target gate advised in 12/36 ordinary windows and 6/36 shifted windows. It produced 17 beneficial recommendations and one harmful recommendation, which lost 0.80 vehicles. Mean gain per eligible window versus production was +1.042 ordinary and +0.624 shifted. The bootstrap intervals were [0.378, 1.880] and [0.162, 1.164], respectively. The original certificate abstained in all 72 windows. The predeclared decision quantile issued 17 recommendations with no observed harm, a secondary comparison with a small number of issued recommendations. These are simulator-defined, one-decision substitutions. [Independent analysis](../../results/csc-regime-residual-analysis-20261118-v2/report.json) · [Figures](../../results/csc-decision-figures-20261118-v1/csc-decision-figures.pdf)

## What failed

The completed 80-episode archive supplies 240 windows across ordinary demand and a shift that doubled intended departures after warmup. The linked analysis reports absolute MAE by action, differential MAE, beneficial and harmful sign recall, pairwise accuracy, selected-action regret, and predicted versus reference advantage for every condition, regime, and decision epoch. Pairwise accuracy uses all ten action pairs, drops reference ties, and gives predicted ties half credit. [Diagnostics](../../results/csc-method-development-20261118-v1/report.json) · [Verified input](../../results/action-transfer-verification-20261112-v3/verification.json)

- Ordinary-test common-mild analytical MAE for KEEP, SWITCH_NOW and switches after 5, 10 and 15 s was 2.09, 3.38, 3.40, 3.21 and 2.87 vehicles. Under shift it was 8.02, 4.35, 4.04, 4.28 and 4.99. On the ordinary test split the aggregate residual correction lowered differential MAE from 2.30 to 2.01 vehicles, while pairwise accuracy fell from 91.4% to 90.4%. Harmful alternatives among positive predictions rose from 5/40 to 23/73. Under shift the corrected predictor overestimated the best predicted alternative's advantage by 2.78 vehicles on average (+1.70 predicted, −1.08 reference). [Diagnostics](../../results/csc-method-development-20261118-v1/report.json)
- The aggregate model adds forecast insertions directly to stopped queues, splits pending vehicles evenly by direction, and uses a shared service rate for two opposing lanes. It omits the observed lane split and in-flight vehicles. Ordinary-test common-mild queue bias was −1.35 vehicles on KEEP and +1.34 on SWITCH_NOW. Its estimated service was 0.40 and 0.80 vehicles/s, versus 0.47 and 0.76 reference stop-line crossings/s. The action-strong model allocated 287.4 units of transition service across ordinary-test SWITCH_NOW rollouts. No crossings were observed during the three measurable transition ticks per rollout. First-tick crossings were unavailable in this calculation. This transition credit is a deliberate perturbation, and can compensate for other errors in aggregate MAE. [Trace diagnostics](../../results/csc-method-development-20261118-v1/report.json)
- The original training set had 12 ordinary-demand episodes. Mean anchored halted queues rose from 14.75 in training to 25.38 under shift, while mean pending counts rose from 0.28 to 7.35 vehicles. On shifted KEEP, common-mild underestimated queue-plus-pending by 7.95 vehicles on average. The reference averaged 13.62 pending vehicles during these windows. Recent actual insertions are an incomplete demand proxy when lane supply limits entry. [Input archive](../../results/action-transfer-evaluation-20261112-v3/dataset.json) · [Trace diagnostics](../../results/csc-method-development-20261118-v1/report.json)
- Evidence was valid in all 72 ordinary-test windows per condition. The full gate blocked all 295 positive candidates across four paired conditions. Median positive advantages were 1.34–1.50 vehicles and median bounds 8.73–16.45. The 19th of 20 episode maxima targets joint action/window optimism rather than the selected alternative at one decision. Full-gate calibration coverage was zero, and comparison selectors inherited that target. Only 29/72 ordinary and 32/72 shifted windows offered any strictly beneficial alternative. [Original collapse diagnosis](../../results/action-transfer-diagnosis-20261113-v2/diagnosis.md)

## Predictor and gate development

The lane fluid model uses captured per-lane stopped and moving states, direction-specific pending counts, a short travel pipeline and the legal signal plan. Service stops during intergreen and can ramp after green. Forecast rates still use past observed insertions. The model simplifies pending insertion as backlog and does not simulate car following or supply-constrained insertion. The original residual implementation supplies a five-neighbor per-action correction. The fresh collector writes predictions and the selected advisory decision before any reference rollout, then verifies exact production-action replay and production-state preservation.

The lane-only model regressed on ordinary historical test ranking, and adding startup and travel alone did not resolve it. A second development comparison used 12 ordinary and up to 12 shifted episodes for residual training and distinct cohorts of 20 ordinary and 12 shifted episodes for selection/calibration. Equal-weight ordinary/shift top-action regret selected the faster lane model with both demand regimes represented in training. The historical ordinary test labels played no role in this selection. [Ablations and selection](../../results/csc-method-development-20261118-v1/report.json) · [Frozen comparison](../../results/csc-regime-residual-freeze-20261118-v1/frozen.json)

| Development metric | Ordinary baseline | Ordinary candidate | Shift baseline | Shift candidate |
|---|---:|---:|---:|---:|
| Outcome MAE, vehicles | 2.37 | 2.71 | 6.72 | 3.04 |
| Differential MAE, vehicles | 1.88 | 1.31 | 3.45 | 1.75 |
| Pairwise accuracy | 89.8% | 92.5% | 77.5% | 90.6% |
| Top-action regret, vehicles | 0.278 | 0.214 | 1.363 | 0.244 |
| Beneficial sign recall | 76.0% | 82.7% | 81.0% | 66.7% |
| Harmful sign recall | 93.9% | 95.2% | 62.7% | 95.1% |

The baseline is the ordinary-trained common-mild residual model. Adding shifted training to that baseline alone reduced shifted regret to 0.644 vehicles. The ordinary-trained faster lane residual alone achieved 0.450. The combination reached 0.244 and sacrificed some shifted beneficial recall. Its ordinary outcome MAE rose even as ranking improved. [Development comparison](../../results/csc-regime-residual-freeze-20261118-v1/frozen.json)

| Gate on candidate, leave-one-episode-out development | Advice | Harm | Mean gain, vehicles/window | Bound violations |
|---|---:|---:|---:|---:|
| Production only | 0/96 | 0/96 | 0 | — |
| Selected-action episode maximum | 20/96 | 0/20 | +0.860 | 6/96 |
| Selected-action decision quantile | 27/96 | 0/27 | +0.958 | 22/96 |
| Action-scaled decision quantile | 28/96 | 0/28 | +0.983 | 23/96 |
| Fixed 30% target with positive-advantage floor | 29/96 | 0/29 | +0.983 | — |

Decision quantiles sample one epoch per calibration episode using a stable ID hash. The selected-action episode maximum instead scores all three choices made by that predictor within each episode. Both use an empirical 20% tail target and report violations across all requested windows. Neither the pooled calibration population nor those violations establish conditional harm control, simultaneous coverage across all windows for decision quantiles, or a guarantee under shift. The fixed-coverage threshold carries no prediction bound and prescribes no advice when the advantage is nonpositive. Its cross-validation metrics were used in selection. The original all-action/all-window certificate is evaluated by the frozen runner as a comparator. Its historical 0/72 coverage per condition is from a different predictor and cohort. [Gate definitions and selection](../../results/csc-regime-residual-freeze-20261118-v1/frozen.json)

### Causal demand reconstruction

For epochs 1 and 2, the candidate counts unique vehicles by due tick from the last 20 completed simulator steps, using already-observed insertion and pending IDs. Epoch 0 uses the insertion forecast because warmup traces are unavailable. Each trace is released after feature extraction. On the 96 development windows the demand forecast and a fixed 50/50 blend reduced differential MAE from 1.474 to 1.471 and 1.462 vehicles, respectively. Both increased regret from 0.225 to 0.248 vehicles. The paired increase was 0.023 vehicles, with a 95% episode-bootstrap interval of [0, 0.059]. The independently evaluated predictor retains its insertion forecast. [Demand comparison](../../results/csc-causal-demand-development-20261118-v2/report.json)

### Differential correction and pair-specific uncertainty

The median of five neighboring differential residuals reduced development regret by 0.018 vehicles per window (95% paired episode-bootstrap interval −0.036 to +0.077), with unchanged shifted beneficial-action recall and lower shifted pairwise accuracy. The ordered-action-pair scale, fit using training-only leave-one-episode-out errors and shrunk toward the global mean, matched the action-scaled decision rule's 28/96 recommendations and net gain. It had 25/96 bound violations versus 23/96 for the action-scaled rule. The median ranker with the learned scale issued 25/96 recommendations with lower net gain. All comparison folds excluded the queried episode from labeled gate fitting, including the original certificate on ordinary episodes. Neither candidate showed enough advantage to replace the independently evaluated predictor or gate. [Differential and advisory comparison](../../results/csc-differential-advice-development-20261118-v2/report.json)

## Resources and independent evaluation

The Windows host exposed 15.64 GiB physical RAM and 12 logical CPUs. At inspection Docker/WSL exposed about 7.57 GiB guest RAM, of which about 5.99 GiB was available. Windows available memory was 1.76 GiB at the initial check, while the WSL host process alone had about 1.98 GiB resident. Collection uses native Windows SUMO, so guest allocation was not the gate that tripped.

The bounded collector uses one fresh episode controller, two single-threaded SUMO processes, and one Python baseline worker. In the first fresh run the controller and two SUMO processes reached 113.3 MiB combined sampled RSS. The worker reached 28.3 MiB in separate samples and the outer collector about 4.2 MiB. Adding those samples gives about 146 MiB of observed process working sets, with no claim of a synchronized process-tree peak or a leak diagnosis. Historical worker sampled RSS peaked at 28.3 MiB per worker even with five admitted tasks. Per-episode processes exit and both simulators are closed on the normal path. Host free memory fell by about 489 MiB, a larger change than the sampled CSC working sets. These observations identify host headroom as the binding resource and leave the source of background fluctuation unresolved.

The lane-only fresh run stopped after 230.2 s at 2,136,977,408 available bytes. Verification recovered 58/72 windows and 58 exact factual replays. The selected candidate's first preflight was 188,645,376 bytes below the startup threshold and started zero episodes. A later host check found sufficient memory and the unchanged freeze completed in 278.5 s. Preflight RAM was 3.61 GiB and the sampled minimum was 2.49 GiB. Peak controller-plus-SUMO sampled RSS was 114.9 MiB. The partial lane-only run was excluded from method selection and effect estimates. [Partial verification](../../results/csc-method-partial-verification-20261118-v1/verification.json) · [Blocked preflight](../../results/csc-regime-residual-evaluation-20261118-v1/preflight.json) · [Completed-run monitor](../../results/csc-regime-residual-evaluation-20261118-v2/monitor.json)

To reproduce the 24-episode evaluation, budget **3 GiB available physical RAM at launch**, **2 GiB available throughout**, about **5 minutes** on the measured host class, and **3 GiB free disk** including the 2 GiB stopping floor. One baseline worker and two single-threaded simulators are sufficient on the observed host.

## Episode-level harm gate

The experimental gate tests four fixed margins of 0, 0.5, 1, and 2 vehicles against a 15% target for the probability of at least one harmful recommendation in a three-window episode. For independent episodes with event probabilities (p_i), the probability of observing no harm is `product(1 - p_i) <= (1 - mean(p_i))^n`. When a margin produces zero harmful episodes, this gives an upper bound for the calibration mixture with Bonferroni correction over the four margins. The gate abstains at that margin if any harmful episode appears. Live selection rejects malformed predictions and invalid evidence flags. The risk-testing framework follows the finite-family principle in Learn then Test. [Primary source](https://arxiv.org/html/2110.01052v5)

| Development rule, same corrected predictions | Advice | Harm | Mean gain, vehicles/window |
|---|---:|---:|---:|
| Positive margin | 41/96 | 7/41 | 0.994 |
| All-action episode maximum, unscaled | 7/96 | 0/7 | 0.426 |
| Selected-action decision quantile | 27/96 | 0/27 | 0.958 |
| Fixed 30% target | 29/96 | 0/29 | 0.983 |
| Episode-harm gate | 26/96 | 1/26 | 0.935 |

These are leave-one-episode-out development comparisons. The episode-harm gate selected the 1.0-vehicle margin in 31 folds and the 0.5-vehicle margin in the fold that held out the sole harmful episode for that margin. The resulting harmful recommendation lost 0.325 vehicles. Its 95% episode-bootstrap gain interval is [0.584, 1.321] vehicles per eligible window. Mean absolute selected-advantage error was 0.946 vehicles in the high-queue stratum and 0.794 in the low-queue stratum. The report supersedes the preliminary worker calculation and includes advice denominators, calibration violations for predictive comparators, and regime-specific results. [Development analysis](../../results/csc-episode-harm-20261118-v2/report.json) · [Risk and utility curves](../../results/csc-episode-harm-figures-20261118-v1/risk-utility-coverage.pdf)

The 32 episodes already informed predictor selection. Fresh independent labeled episodes, a fixed predictor and gate family, and matching regime weights are required for prospective risk control. With zero observed harm, this rule needs at least 27, 42, or 86 calibration episodes for 15%, 10%, or 5% targets at 95% family confidence. A pooled episode-risk bound cannot establish harm conditional on advice or risk within either regime. The existing independent evaluation remains evidence for the fixed gate alone.

### Prospective study

The new source-bound freeze fixes 48 fresh calibration episodes and 24 fresh evaluation episodes, both with a 5:3 ordinary-to-shifted mixture. The earlier training and predictor-selection cohorts remain fixed. The experiment retains the four margins, 15% risk target, and 95% family confidence. An event is any issued recommendation with simulator-reference advantage below −1e−9 vehicles in a three-window episode. For 48 independent calibration episodes and zero harmful episodes at a margin, the upper bound is 8.72%. A margin that never recommends still has an episode harm endpoint of zero, so its observed coverage and utility must be reported alongside the bound. A pooled bound applies to the declared mixture. Follow-up comparisons use paired episode resampling within the two traffic regimes.

Collection is pending. The comparable native SUMO run completed 24 episodes in 278.5 seconds, so 72 episodes would take about 14 minutes at that rate. The new freeze allows 25 minutes and retains the 2 GiB memory and disk stopping floors. The launch planning reserve is 3 GiB available physical RAM and about 4 GiB disk space, including the disk floor. [Prospective freeze](../../results/csc-risk-prospective-freeze-20261119-v1/frozen.json) · [Launcher and analysis](../../experiments/csc_risk_prospective.py)

## Temporal-transfer execution status

The temporal-transfer v2 freeze matches the prior incomplete archive. Its archived source and pinned SUMO environment verify. The collector has no resume entry point. The prior run encountered the 2 GiB floor after 717.2 seconds and yielded 148 of 300 verified windows. Initial available RAM for this session was 2.08 GiB, below the 2.375 GiB preflight requirement. Later checks rose above the formal start threshold but remained below the prior failed run's 2.72 GiB initial headroom. At the prior collection rate, budget about 25 minutes and roughly 2.4 GiB of output plus the 2 GiB disk reserve. No new temporal effects were estimated. [Prior partial verification](../../results/factual-transfer-final-partial-verification-20261113-v1/verification.json)

## Publication disposition

The strongest supported contribution is a reproducible paired-intervention case study showing that mean outcome error, action regret, coverage, and harm answer different questions. The new predictor improves independent ranking within the tested setting and the gate has measured coverage and a harmful decision. Queue-based control and rolling-horizon use of approach data are established. The evidence supports an empirical engineering result within the declared simulator and leaves formal harm control and temporal transfer unresolved. [Max-pressure original paper](https://doi.org/10.1016/j.trc.2013.08.014) · [SURTRAC field study](https://publications.ri.cmu.edu/smart-urban-signal-networks-initial-application-of-the-surtrac-adaptive-traffic-signal-control-system) · [Conformal Risk Control](https://proceedings.iclr.cc/paper_files/paper/2024/file/f3549ef9b5ff520a7e41ff3cc306ab2b-Paper-Conference.pdf)
