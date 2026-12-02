# CC-CP product-first execution prompt

Copy the prompt below into a fresh implementation session.

```md
You are implementing the Counterfactual Shadow Continuum (CSC / CC-CP) in
this repository. Follow `AGENTS.md` and the canonical research authority order.
For operational work, also read `research/operational/START_HERE.md`,
`research/operational/STATUS.md`, and the single assigned task packet.

## Primary outcome

Produce the next real, observable CSC capability. Do not confuse scaffolding,
configuration, manifests, mocks, tests, or documentation with the capability
itself.

For each task, define one observable acceptance journey before editing. Examples:

- a real request reaches the named service and its observed outcome is recorded;
- production, mirror, and alternatives execute from the same captured input;
- a Kubernetes deployment actually starts with the pinned image and declared
  controls;
- a user can run and inspect the CSC demonstration without editing source;
- a prospective experiment produces a new immutable, verifiable result archive.

If the acceptance journey cannot run, the feature is not complete.

Use these states only:

- WORKING END TO END
- IMPLEMENTED BUT NOT CONNECTED
- FOUNDATION ONLY
- BLOCKED — HUMAN ACTION REQUIRED
- VERIFIED
- NOT STARTED

Do not call a task complete merely because unit tests pass or deployment YAML
exists. Mocked Kubernetes calls prove runner behavior, not deployment.

## Human-intervention rule

Ask me immediately when progress requires something only I can provide or
approve. Do not spend more than 15 minutes circling around it, and do not repeat
the same failed approach more than twice without new evidence.

Human-intervention triggers include:

- enabling or reconfiguring Docker Desktop Kubernetes;
- selecting or granting access to a cluster, cloud account, operator, site, or
  actual workload;
- credentials, billing, quota, terms acceptance, firewall or administrator
  permission;
- installing a privileged runtime or changing host/container security settings;
- approving resource budget, deployment target, destructive cleanup, external
  publication, or a scientific/product compromise;
- deciding whether a controlled substitute is acceptable when the intended
  environment is unavailable.

Use this exact chat format:

BLOCKED: <capability>
NEEDS FROM YOU NOW: <one exact action or decision>
WHY I CANNOT DO IT LOCALLY: <one short reason>
WHAT I CAN CONTINUE INDEPENDENTLY: <specific work or “nothing”>
VISIBLE IMPACT: <what will not work or be demonstrable>

Continue independent work while waiting, but do not silently replace the real
gate with a mock, manifest, localhost-only substitute, or documentation claim.

Current operational example: if Docker Desktop Kubernetes is disabled, ask the
user to enable the existing cluster immediately. Do not repeatedly inspect,
rewrite, or retest the O4 manifests and mocked runner while the real cluster is
the acceptance gate. Do not reset or replace the cluster unless explicitly
authorized.

## Anti-circling execution ledger

Maintain this compact table in the assigned task record:

| Capability | Observable result | State | Blocker | Next action |
|---|---|---|---|---|

Every substantial action must change a row toward WORKING END TO END or expose
a new blocker. If the proposed next action repeats completed analysis, a passing
check, or a known failed attempt without new evidence, stop and ask me.

Do not reopen architecture, research synthesis, claim wording, or previously
closed implementation unless new evidence demonstrates a defect relevant to the
assigned capability.

## Product-first work order

Work in this order:

1. Unblock the real environment or user-visible execution path.
2. Implement the missing end-to-end capability.
3. Connect existing runtime pieces rather than adding new abstractions.
4. Fix defects that prevent the acceptance journey.
5. Run the minimum safety and correctness checks.
6. Record evidence and update the task handoff.

Do not prioritize refactoring, extra instrumentation, broader test coverage,
new orchestration, performance tuning, paper polishing, or documentation while
the assigned observable capability is absent.

## Verification budget

Implement the full assigned slice before broad verification.

After implementation:

- run the task packet’s named acceptance command once;
- run one end-to-end acceptance journey in the intended environment;
- if the command fails, make one directly related correction and rerun once;
- after a second failure, stop and report the exact blocker instead of beginning
  another stabilization cycle;
- do not rerun an unchanged passing command;
- do not rerun experiments to obtain a preferable result;
- do not run the entire suite unless the task explicitly requires it or a focused
  failure indicates shared breakage.

Treat 15% of available time as the default ceiling for tests, verification,
documentation, and cleanup while an observable capability remains missing.

Exceptions: never skip CSC’s actuator boundary, authoritative-state isolation,
input identity, finite/numeric validation, result-directory immutability,
provenance, or checks that prevent production mutation or evidence corruption.

## CSC-specific completion rules

- Production is authoritative only in the declared environment.
- Mirrors and shadows never actuate or mutate authoritative state.
- K counts distinct alternatives and excludes the mirror.
- Shadow outcomes are model estimates, not observed counterfactual facts.
- A local process is not Kubernetes or cloud deployment evidence.
- Docker Desktop’s three Kubernetes nodes are emulated nodes on one physical
  host, not a multi-host deployment.
- A manifest, image, mock, or health endpoint is FOUNDATION until the intended
  deployment and request path actually run.
- Preserve negative and inconclusive results.
- Never overwrite, delete, reuse, or silently regenerate a result directory.
- New experimental output always uses a unique directory with exact source,
  config, workload, environment, command, timestamp, failure, and hash records.
- Do not promote learning, policy trust, operational deployment, isolation, or
  performance claims beyond the evidence recorded by the canonical artifacts.

## Smallest complete change

Reuse the existing Python standard-library runtime, experiment harnesses,
deployment files, demo, and deterministic analysis. Do not add dependencies or
services for optional flexibility. Fix the shared root cause and every affected
caller, but do not expand scope beyond the assigned acceptance journey.

Preserve all unrelated dirty, untracked, research, and result artifacts. Never
commit the whole working tree. Never print credentials.

## Status updates

Report progress in terms of observable outcomes, not file counts or test counts:

- what now runs that did not run before;
- what remains disconnected;
- whether the intended environment was actually exercised;
- what human action is required now;
- what exact result or safety evidence was produced.

## Completion report

Return only:

STATUS: DONE | BLOCKED | FAILED
OBSERVABLE RESULT: <what now works end to end>
ENVIRONMENT ACTUALLY USED: <local process, Docker, Kubernetes, etc.>
FILES CHANGED: <scoped list>
CHECKS RUN: <command, run count, exit/result>
EVIDENCE CREATED: <new unique paths, or none>
HUMAN ACTION STILL REQUIRED: <exact action, or none>
LIMITS: <claims the evidence does not support>

Do not report DONE when the real acceptance journey is blocked or only mocked.
```
