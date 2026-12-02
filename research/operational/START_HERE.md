# CSC operational implementation harness

Status: implementation started, 2026-11-07. Operational deployment NOT established.
Question: can CSC produce reproducible counterfactual evidence alongside a cloud service?

## Read in this order
1. `AGENTS.md`.
2. This file.
3. Your assigned task file. Read only the code that task names.

CSC is a cloud/edge architecture. Traffic is its existing laboratory domain.
Production is the only authoritative branch. A mirror repeats its action in a
model. Alternatives test different actions in models. K excludes the mirror.
Model predictions are not measured outcomes. Keep these fields separate.

## Agent contract
- Implement only the assigned task. Use Ponytail full: reuse code and the standard library.
- Do not run Ponytail audit/review or recruit another reviewer.
- State the files you will touch; preserve unrelated changes.
- Run the named acceptance command once after implementation.
- If it fails, make one directly related correction and run that command once more.
- After a second failure, stop with the failure output. Do not relax the assertion.
- A new material defect may receive a new task from the orchestrator; do not silently reset the budget.
- Do not rerun experiments to improve their result. Save each run in a new directory.
- Never edit `results/`, historical closures, trust decisions, or learning restrictions.
- Never commit the whole working tree. Never print credentials.
- Report DONE, BLOCKED, or FAILED; files changed; command/exit code; remaining limitation.

## Work sequence (one task at a time)
| Task | Deliverable | Exit condition |
|---|---|---|
| O1 | Bounded HTTP observation recorder | Local fixture tests pass; unique evidence manifests and failures retained |
| O2 | Cloud decision adapter | Same captured workload/state drives production observation, mirror and two alternatives; model identity explicit |
| O3 | Owned service pilot | Real requests reach a named service; observed latency/errors recorded separately from predictions |
| O4 | Reproducible deployment | Pinned image/runtime identities, resource limits, credentials separated, bounded cleanup and rollback |
| O5 | Prospective evaluation | Protocol frozen before collection; baselines, repeats, holdout workloads, failure accounting and analysis scripted |
| O6 | Operational deployment | Named operator/site, actual operating workload, agreed acceptance criteria and supervised deployment evidence |

O1 is a measurement scaffold, not a CSC integration or a TRL increase.
For O2 choose one cloud action family: replica-count evaluation for an HTTP service.
Use isolated replicas or a declared model for alternatives; never change the authoritative service from a shadow.
The selected O2/O3 environment is Docker Desktop Kubernetes. It is a controlled
local testbed on one physical host. Treat its three nodes as emulated nodes.
Before O6 the user must identify an operator, actual use case, sustained workload,
access and resource budget.
Do not assume Docker Desktop's three nodes are separate physical hosts.

## Reproducibility
Base HEAD observed: `b3d2a390590069d2528f1ad8329582c094c98bb4`.
Gate B and Cycle 7 changes are already present but uncommitted. Do not discard or
silently include them in a new commit. Freeze exact relevant file hashes for local
checks. Before publishable measurements, create a scoped source snapshot/commit,
pin dependencies and images, archive config/seeds/workload identity, commands,
timestamps, environment, per-request outcomes, failures, and artifact hashes.
Record the distinction between laboratory fixture, controlled cloud testbed and
operational pilot. Test passing alone never proves an operational deployment.

## Current infrastructure
OpenCode v2.2.6; Ponytail 5.3.3 registered using `opencode plugin add
@dietrichgebert/ponytail@5.3.3`; `opencode plugin list` reports it installed.
No model/provider is forced. Use the configured model or explicitly select an available provider/model.
Do not assume the example name DeepSeek v4.1 is an available model identifier.
The legacy `csc-gateb-registry` is stopped. Its previous evidence used node preload
and `imagePullPolicy: Never`; the new pilot may reuse deterministic node preload
with a new image identity. Do not depend on the broken registry-mirror route.
Do not overwrite the frozen image or modify historical Gate B manifests for a new pilot.

## Cleanup rule
Age does not imply unused. Only remove reproducible generated caches from a
specific allowlist. Preserve source, untracked work, image archives and research
archives until their references and backup/reconstruction path have been checked.

## Evidence and limits
Current authority: `research/RESEARCH_STATUS.md`; Gate B has incomplete enforcement
rows. Domain transfer and prospective validity remain unestablished. Learning is
blocked. The public traffic demo is illustrative, not operational evidence.
An IEEE submission needs a clear contribution, valid comparisons, reproducible
methods and honest limitations. Acceptance is not guaranteed by a TRL label.

Next action: enable the existing Docker Desktop Kubernetes cluster, preload the
frozen O4 image into all three node runtimes, and execute the bounded O4 runner
once. Do not reset the cluster or use the legacy registry mirror.
