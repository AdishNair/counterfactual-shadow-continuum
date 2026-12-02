# CSC context for Claude

**Status date:** 2026-12-02
**Use with:** `CLAUDE_CURRENT_STATUS_20261202.md` for the current measured state.

## What CSC is

Counterfactual Shadow Continuum (CSC) is a research prototype for evaluating
the likely consequences of actions that were *not* taken. At a decision point,
it keeps one authoritative production path and can execute non-authoritative
counterfactual branches from the same captured state.

The terms are strict:

- **Production** is the only branch allowed to affect authoritative state.
- **Mirror** is a same-action, non-actuating branch. It helps measure the gap
  between a model or replay and production.
- **Alternative shadow** is a non-actuating branch that evaluates a different
  legal action.
- **K** is the number of distinct alternative actions. It excludes the mirror.
- A shadow result is an estimate or reference outcome within its declared test
  environment. It is not automatically a real-world counterfactual fact.

CSC is therefore not a system that autonomously changes a traffic signal,
replica count, or any other production policy. The prototype is intentionally
advisory-only while reliability and safety questions remain unresolved.

## What the project intended to establish

The project has three connected goals:

1. **Technical:** preserve an authoritative production path while collecting
   isolated evidence about mirrors and alternative actions.
2. **Decision quality:** predict action differences accurately enough to rank
   alternatives, identify harmful choices, and make useful selective advice.
3. **Systems relevance:** show that the same separation and evidence path can
   run outside a laptop, including bounded cloud-worker execution.

The intended contribution was never merely a lower factual prediction error.
For CSC to be useful, alternative-action ordering, regret, harmful-versus-
beneficial discrimination, calibrated abstention, and evidence integrity all
matter.

## What has been implemented

- The core asynchronous CSC coordinator, branch lifecycle, evidence ledger,
  replay path, gateway boundary, and non-actuating mirror/alternative semantics.
- SUMO traffic experiments with action-specific alternatives and reference
  rollouts.
- A lane-aware, regime-balanced traffic predictor replacing the weaker
  aggregate approach in the improved method-development line.
- Selective advice gates that can abstain when evidence is inadequate.
- A queueing/cloud fixture and Kubernetes demonstration runner.
- Remote Kubernetes execution for the faculty demonstration, using an explicit
  cluster context. The worker image is digest-pinned, non-root, and ARM64
  compatible.

Implementation is not equivalent to validation. The code enforces the intended
branch roles in its declared environments, but that does not make the predicted
counterfactual outcome true outside those environments.

## What has been measured

### Improved simulator-side action ranking

The strongest completed independent evaluation of the improved lane predictor
is `results/csc-regime-residual-evaluation-20261118-v2/`. It contains 24
episodes, 72 decision windows, and 72 exact production replays. Against the
original aggregate residual predictor, the improved predictor reduced
top-action regret by 0.549 vehicles per window. The paired,
regime-stratified bootstrap interval was 0.264 to 0.853.

The fixed gate issued 18 recommendations in that experiment, including one
harmful recommendation. The result supports improved ranking in that declared
SUMO setting. It does not prove safe advice, a formal risk guarantee, or
transfer to real traffic.

### External cloud worker demonstration

`results/csc-faculty-403339c09a/` is a passed, hash-verified external
single-node Kubernetes run. Three remote non-authoritative worker Jobs pulled
a pinned ARM64 image, completed, and returned comparison evidence. The
authoritative faculty service remained local.

`results/csc-faculty-f0a0db8c5c/` is the companion injected-failure run. Two
workers completed and one failed as injected. The comparison returned an error
for missing worker evidence rather than issuing advice or actuating anything.

This is real remote-worker execution, not proof of a real operating cloud
system. It has no managed multi-node cluster, customer workload, remote
authoritative service, load/soak study, or broad security-enforcement claim.

### Isolation and containment evidence

The original Gate B A1--A14 table is frozen historical evidence. A later,
separate follow-up reports A6, A7, A8, A12, and A14 as PASS; A13 remains
INCONCLUSIVE and its PID subtest was not run. The source is
`results/gateb-followup-20261111T094758Z-5d8f70e4/analysis-01/verified-results.json`.
This supplements the original table; it does not rewrite it.

## What did not work or remains unresolved

- The original full reliability certificate had near-zero useful held-out
  advisory coverage. Its positive reliability-method claim is not supported.
- Three new prospective-risk collections in December are incomplete and cannot
  be analysed: v1 stopped at 69/72 episodes, v2 was interrupted after six, and
  v3 stopped at 70/72. The v1 and v3 manifests report a runtime/resource stop.
- The current evidence does not establish calibrated safe recommendations,
  formal conditional safety, or reliable transfer under arbitrary demand shift.
- There is no field deployment or physical traffic validation.
- There is no evidence that CSC should autonomously promote a shadow action to
  production. Learning and automatic policy promotion remain blocked.

## How to reason about the repository

1. Treat `results/` archives as immutable evidence. Do not overwrite, delete,
   regenerate, or pool incomplete runs as if they were completed experiments.
2. Start with `AGENTS.md`, then `research/RESEARCH_CONTEXT.md`,
   `research/RESEARCH_STATUS.md`, and
   `research/CLAIM_EVIDENCE_MATRIX.md`.
3. Keep implementation, local test evidence, controlled deployment evidence,
   simulation results, and operational validation separate.
4. Do not downgrade the production-only actuator boundary to make a demo easier.
5. Do not select or retune a method on independent test outcomes and call the
   same outcome confirmation.

## Useful next work

The immediate technical question is why prospective collection hits the
wall-time stop while host memory is above the safety floor. Diagnose episode
duration, cleanup, and timeout accounting before defining any new frozen
successor protocol. The next cloud step, if authorized, is to deploy the
authoritative faculty service itself remotely and run a predeclared bounded
workload and failure study, while keeping shadow branches non-actuating.

For the latest exact results and blockers, read
`CLAUDE_CURRENT_STATUS_20261202.md`.
