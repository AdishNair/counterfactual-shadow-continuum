# Minimal CSC/domain interface

**Status:** Versioned first-party seam implemented and locally tested,
2026-11-12. Comparative benefit and cloud deployment remain unestablished.

## Implemented boundary (2026-11-12)

`csc/domains.py` allowlists `traffic-j1-v1` and `cloud-replicas-v1`; serialized
inputs cannot select arbitrary imports. `csc/cloud_domain.py` supplies cloud
state, events, replica actions, a queueing test world and a fluid estimator.
Both domains use the existing asynchronous coordinator, BranchManager,
cold/warm worker entrypoint and reset checks, PendingShadowLedger, comparison,
storage and production gateway. Cloud synchronous execution is rejected;
legacy traffic synchronous execution remains available.

Legacy anchors retain schema 1; cloud anchors use schema 2 with a domain ID.
Branch/config domain IDs default to J1 for legacy callers. Runtime manifests
declare source-contract version 2 with adapter dependencies; the verifier retains
the exact version-1 dependency closure for legacy manifests. Meaningful K limits
derive from each domain's action set. Cloud actions select 1/2/3 replicas with a
two-tick scaling delay. One tick is one second, request work is CPU-seconds,
throughput is requests/second, latency is seconds and resource use replica-seconds.
The declared utility is normalized cost, not money. Latency summaries condition
on completed requests; zero-completion summaries use zero sentinels that must be
read with `completed_requests`/`final_queue`, never as zero-latency service.

Cloud inputs are realized workload replay, not a future-arrival forecast.
Production is authoritative only in the software world. The earlier O4 HTTP
pilot and O5 SUMO harness remain separate implementations and are not
retroactively reclassified as shared worker-core experiments.

Evidence: `results/csc-core-gate-20261111-v1/gate.json` records 201 tests passing
with unchanged sources (79.439 s test time). Six adapter tests exercise real
cold/warm agreement, recycling, authority, scaling, malformed inputs, evidence
loss, trajectory equality and source-checked replay. Two campaign analysis tests
passed separately. The frozen design is
`results/csc-architecture-freeze-20261112-v3/frozen.json`. The 324-run comparison
has now completed with exact production/workload trajectory agreement in both
domains. V2 remains unchanged and was superseded before collection to make the
scheduler workloads discriminate. The independent long run reached 80.15%
complete measured sets and exposed 275 failures. A reservation correction is
post-collection/local-test evidence only; reproduce measurements from copied v3
source. Full disposition: `research/operational/CSC_SCIENTIFIC_DECISION.md`.

The remaining sections preserve the original 2026-10-06 proposal and readiness
assessment. They describe the starting point and broader intended contract,
not the full validation status of the implemented seam above.

## Question, evidence and method

What smallest interface separates reusable CSC lifecycle/accounting from traffic
without relaxing production authority or changing existing evidence semantics?
This contract derives from `research/evidence/cycle4/domain_adapter_readiness.md`, the
CodeGraph/source survey of `csc/contracts.py`, `csc/branches.py`,
`csc/world.py`, `csc/compare.py`, `csc/pending.py`, `csc/safety.py`, and
`experiments/replay.py`. No generalization experiment or code refactor was
performed for this artifact.

## Proposed contract

O5 implementation note (2026-11-11): `csc/sumo_adapter.py` now implements a
specialized `sumo-j1-straight-v1` seam using existing J1 state/anchor types and
the existing production gateway. It records current queues and past-rate
forecasts, executes capability-bound SUMO production, and gives pure predictors
only serialized aggregates. A separate trusted evaluator owns microscopic
state/future demand for offline references. This does not implement the general
plugin contract below or demonstrate a second domain. See the frozen
`research/operational/O5_SUMO_PROTOCOL.md` and canonical research status for evidence.

| Domain responsibility | Minimal interface and invariant |
|---|---|
| State codec | `capture_state() -> canonical bytes`; `validate_state(bytes, schema_version)`; `hydrate(bytes) -> fresh state`. Include domain/site ID, version, watermark, deterministic RNG state and policy context. Core hashes canonical bytes and binds them to epoch/run identity; hydration must preserve exact identity. |
| Actions | `validate_action(action)`; `alternatives(state, production_action) -> ordered distinct actions`. Stable IDs, declared semantics and priority. Exclude the production action and duplicates; report requested/admitted/completed K separately. |
| Production policy | `decide(state, policy_config) -> action`. The domain owns state interpretation. The core owns the authoritative identity/capability gateway and never gives that capability to a shadow adapter. |
| Inputs | Versioned event codec and window contract with site, sequence, epoch, canonical input hash and declared exogenous semantics. A fresh per-task input buffer consumes only its assigned window. |
| Authoritative environment | `snapshot_state`; `apply_action(action, capability, correlation_id)`; `step(event)`. Keep this adapter behind the production gateway. Domain state mutation is never an interface exposed to workers. |
| Non-actuating model | `evaluate(anchor, action, events, model_config, rng_contract) -> estimated outcome`. Create/reset a fresh model for each assignment; return no production credentials/handles. Retained caches require declared immutability/action-state independence or clearing. |
| Outcome metrics | Versioned named metrics, units, validity bounds and `utility(metrics, utility_config)`. The core validates finite bounded schemas and provenance; the domain defines the scientific meaning. Mirror epsilon is a domain utility difference, not a universal error bound. |
| Trajectory distance | Optional separately versioned distance over comparable trajectories, with units and timing contract. Traffic queue L2 does not become a generic uncertainty certificate. |
| Replay | Source-pinned production and shadow replay adapters reproduce declared deterministic outcomes from saved anchor/action/input/config/seed. Artifact, source, schema and input identity checks precede replay. |

The core owns run/epoch/branch identities, canonical hashes, branch roles,
lifecycle, bounded admission, workers/transport, deadlines, retained-history
policies, provenance/comparability joins, immutable artifacts, and restart
identity. A domain adapter supplies dynamics and semantics, never admission
authority or permission to promote estimated outcomes into production facts.
Runtime accounting may handle arbitrary distinct K; the traffic action set
`NS_GREEN`, `EW_GREEN`, `BALANCED` has at most two meaningful alternatives to
each production action.

## Findings and implementation boundary

Existing source still binds `State`/`Anchor.hydrate` to J1 queues, validates fixed
traffic actions, selects production actions from NS/EW demand, computes traffic
utility, and reconstructs traffic worlds during replay. The reusable core above
is a proposed separation of responsibilities, not an implemented plugin API.
Keep orchestration configuration (pool capacity, deadlines, retention) separate
from future domain/model configuration; include both version identities in every
assignment/result. Capability creation stays outside either serialized config.

The independent authored reference must not reuse the transition/metric
implementation of either production or SEM. Sharing a well-defined codec is
different from sharing dynamics; adapter extraction must preserve that boundary.

## Limitations, open questions and next actions

The interface has only been assessed against traffic. Arbitrary action schemas,
different event causality, continuous state, nondeterministic outcomes and live
environment capture remain untested. Before extraction, freeze contract versions
and cover present traffic behavior with cold/warm/replay/authority regression
tests. Then extract one boundary at a time without changing those outcomes.
Defer autoscaling and any second domain until that regression gate and a
separately authorized domain protocol exist. Neither async cadence nor warm
worker correctness establishes domain independence.
