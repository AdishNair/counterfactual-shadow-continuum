# Cross-domain architecture study

Status: feasible campaign complete, 2026-11-12. Final architectural verdict:
**INCONCLUSIVE**. See [CSC_SCIENTIFIC_DECISION.md](CSC_SCIENTIFIC_DECISION.md)
for the 324-run comparison, independent sustained/quota results, post-collection
correction and compiled manuscript. The reconstruction/pre-collection assessments
below retain their chronological scope; their blocked-state instructions are
superseded by that completed disposition.

Question: does a shared authority-preserving evaluation lifecycle provide useful
decision evidence across traffic and cloud allocation, beyond conventional bounded
alternative evaluation? Decision D and blocked learning/promotion remain unchanged.

## Source reconstruction and core definition

The existing `csc/contracts.py`, `branches.py`, `warm.py`, `pending.py`,
`compare.py` and `safety.py` mix reusable lifecycle with J1 state, actions and
metrics. `cloud_pilot_coordinator.py` is a separate request comparison harness;
O4 is not evidence that cloud decisions use the same core. O5's SUMO harness
uses traffic contracts and independent simulator references, not a general adapter.
The domain interface document is explicitly proposed. Preserve all three paths.

Extract only state/event decoding, action/policy semantics, model construction,
metric validation, utility and trajectory distance. Keep bounded executors,
worker processes, reset checks, assignment/result identity, deadlines, ledger,
storage and production gateway common. Legacy J1 anchors remain schema 1; new
domain anchors use schema 2 and an allowlisted versioned domain ID. No dynamic
imports from serialized input and no production capability in worker requests.

## Hypotheses and competing explanations

H1: timely complete requested-set evidence per compute improves over FIFO/EDF
under identical request sets, capacity, deadlines and workload. Ordinary overload
and choosing a smaller action set are competing explanations, not novelty.
H2: past mirror errors add prospective error/ranking information beyond context,
horizon and past alternative residuals. Same-window correlations are post hoc.
H3: the same worker/lifecycle/provenance/admission/gateway code executes distinct
state/action/input/metric contracts correctly. Two adapters alone cannot establish
comparative development cost, physical validity, or an original architecture.

These are novelty hypotheses, not established contributions. Prior-art source
retrieval precedes claims of differentiation. Simulator accuracy versus stationary
persistence is not evidence for any architectural hypothesis.

## Development acceptance

Execute J1 and cloud allocation through the same BranchManager, worker entrypoint,
PendingShadowLedger, OutcomeComparisonEngine and ActuatorGateway. Reject foreign
domain/action/anchor/input/result identities, malformed values and unauthorized
mutation. Cover cold/warm execution, failure/replacement, and retained production
trajectory identity. Cloud actions select 1/2/3 replicas in a bounded queueing
test world with explicit scaling delay, finite queue and request timestamps.
Model estimates and controlled queueing-world outcomes are not physical cloud
observations. A later disposable Kubernetes study is required for deployment claims.

## Experimental governance

Development tests/smokes are exploratory. Before confirmatory collection, freeze
the exact source snapshot, hypotheses, primary/secondary outcomes, seed unit,
factorial cells, budgets, finite repetitions, sample-size rationale, relevant
effect size, tests and exclusions in a new protocol/manifest. No historical run
identity or frozen protocol may be reused. Preserve all failures. Heavy execution
requires at least 2 GiB available host memory and safe disk/process margins.

## Implemented changes and validation

`csc/domains.py` and `csc/cloud_domain.py` now supply allowlisted versioned
state/event/action/model/metric semantics. The existing asynchronous coordinator,
branch manager, worker/reset lifecycle, evidence ledger, store, comparison and
production gateway execute both J1 and cloud queueing worlds. Replay is
domain-aware. Traffic remains the default; cloud synchronous mode is explicitly
unsupported. No historical source or results were rewritten.

`results/csc-core-gate-20261111-v1/gate.json` records the complete 201-test gate,
exit 0, 79.439 s test time, no source change. Its runtime/test hashes were checked
again on continuation. `tests/test_architecture_study.py` adds two passing tests
for the 324-cell design and original denominators/drain accounting. These are
local checks, not deployment or scientific benefit measurements.

The frozen comparative specification is
`results/csc-architecture-freeze-20261112-v2/frozen.json`, SHA-256
`7e7f562241b9900ebd08ae025793b1febd35198c4d9dc71b0268735e429f439f`.
V1 is retained, superseded before collection to complete package/fixture source
closure. `results/csc-resource-preflight-20261112-v1/preflight.json` records
1,825,751,040 available host-memory bytes against 2,147,483,648 required.
No campaign run identity was attempted. Docker's 8,131,809,280-byte allocation
is a different quantity from Windows available physical memory. The historical
Cycle 6 preflight used `GlobalMemoryStatusEx` on Windows, so that recorded failure
establishes insufficient host available memory, not a Docker quota failure.
Its specific cause among concurrent workloads/WSL allocation is not archived
well enough to determine retrospectively. No unrelated workload was stopped.

## Historical evidence independently reduced

The existing Gate A verification artifact
`research/cycle6/tables/gate_a_verification_replay.json` has SHA-256
`3039c3da1b926a2672cc67928f5764752f054b1369932b052521d2eee3a0d6bd`.
Its completed-run replay counts sum to 65,207 and mismatches to zero. Direct
reduction of the three raw warm-K2 summaries per condition gives normal median
0.9622222222, delay120 median 0.0022222222, delay400 median zero. This verifies
the reported reductions; it is not a new replay campaign or corrected-source
performance measurement.

`results/csc-mirror-posthoc-20261111-v1/` contains 144 policy-indexed windows,
six seed clusters, horizon/scenario sensitivity, associations, risk/coverage and
negative controls. Exact original analysis bytes were reconstructed and SHA-256
verified in the new `results/csc-mirror-source-20261111-v1/` after adding a
passed-input-status guard to the working script; the original result was untouched.
Mirror-error/alternative-MAE Pearson is 0.563 and Spearman 0.450. Spearman with
ranking failure is 0.133 (descriptive seed-bootstrap 95% interval -0.066 to 0.264),
with regret 0.148 (-0.063 to 0.303). The context-only MAE score has Pearson 0.537;
24.7% of context-preserving seed permutations reach the observed mirror/MAE
Spearman association. These diagnostics do not establish incremental mirror
information, prospective validity or statistical equivalence. The restored O5
windows do not justify an invented chronological history.

## Closest primary sources and novelty limits

The available Firecrawl CLI retrieved these sources; Firecrawl MCP was absent.
Raw captures and paper-index passages are in this directory with `csc_` names.
`CSC_PRIOR_SOURCE_MANIFEST.json` identifies their URLs and SHA-256 values.
Search results are discovery evidence, not verification of all suggested papers.

- [Diffy](https://github.com/twitter-archive/diffy) multicasts requests to a
  candidate and two copies of the known-good implementation, comparing the latter
  to identify response noise. A duplicate same-action evaluator is therefore not
  CSC's independent contribution. This is primary implementation documentation.
- [Production-driven patch generation](https://doi.org/10.1109/ICSE-NIER.2017.8)
  is verified by publisher-deposited Crossref metadata. Mechanism passages were
  read in the authors' expanded [Itzal preprint](https://arxiv.org/abs/1609.06848),
  not the inaccessible IEEE article. Itzal duplicates production requests into
  sandboxed patch-generation/regression services and uses read-only production
  data access; its target is patch repair, not alternative control actions.
  CSC's non-actuating duplication/isolation is not distinctive by itself.
- [Simplex, CMU/SEI-96-TR-006](https://sei.cmu.edu/library/an-architectural-description-of-the-simplex-architecture/)
  uses a proven safety controller to take over from an unproven controller before
  system failure. The full report and its formal safety/liveness description were
  read. CSC currently collects estimates without validated controller promotion;
  that scope difference is not a demonstrated improvement on runtime assurance.
- [SelectiveNet](https://proceedings.mlr.press/v97/geifman19a.html) jointly learns
  prediction and rejection to improve risk/coverage. The official proceedings
  abstract verifies this mechanism, not every experimental detail. CSC's current
  comparison gaps are not a trained or prospectively validated reject option.
- [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/) describes
  tail-tolerant systems and utilization tradeoffs. The primary author-hosted
  abstract was verified. Its scope prevents presenting redundant execution or
  tail-aware resource tradeoffs as independently new; no detailed algorithm
  comparison is claimed from that abstract alone.
- [CausalSim](https://arxiv.org/abs/2201.01811) explicitly addresses traces that
  change under interventions, using causal modeling and randomized collection.
  Author-preprint full-text passages were inspected. CSC's declared exogenous
  replay assumption does not solve this causal-identification problem.
- [Before Agents Act](https://arxiv.org/abs/2609.34376) is a preprint, not verified
  here as peer-reviewed. Paper-index full-text passages describe witness selection
  and scheduling with freshness, deadline, diversity and resource constraints.
  Thus broad evidence-aware scheduling claims require a substantially narrower
  mechanism and direct comparison; CSC's fixed admission alone establishes none.

These are verified mechanism overlaps, not an exhaustive priority search or proof
that no contribution can exist. H1 remains a comparative question; H2 remains a
prospective information question; H3 has local implementation evidence only.

## Scheduling diagnosis from actual source

`execute_shadow` sleeps for the injected assignment delay while retaining its
executor/worker slot. With three workers, K=2 plus one mirror and 40-ms pacing,
nominal demand is 75 assignments/s. A 120-ms lower bound per assignment gives
an ideal upper capacity of 25 assignments/s before additional work/transport.
The bounded executor retains permits until physical removal, including canceled
work. This is ordinary overload, not evidence of an original CSC phenomenon.
The frozen sweep will measure the operating boundary; these calculations do not
substitute for its matched resource observations. Mirror-first and FIFO submit
the same order in this workload; nonpreemptive EDF also shares that order under
common relative deadlines. Whole-set capacity admission is an ordinary comparator.

## Limitations, open questions and next executable action

Architectural differentiation, matched comparative benefit, prospective mirror
value, physical cloud decisions, memory/PID closure, sustained execution and
multi-host behavior remain unestablished. Cloud metrics are software-world units,
not observed infrastructure latency/cost. The old HTTP pilot does not fill that gap.
No final GO/PIVOT/STOP/INCONCLUSIVE verdict is assigned while the requested study
is unfinished. Decision D and blocked learning/promotion remain unchanged.

The pre-collection v2 command was superseded before any execution. V2 and its
unused intended output identity were preserved; current source includes a
post-collection correction, so measurements must be reproduced from copied v3
source. The completed disposition and final Claude handoff provide exact commands
and evidence locations. No further automatic experiment cycle follows this closure.
