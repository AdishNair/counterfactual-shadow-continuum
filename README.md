# Counterfactual Shadow Continuum (CSC)

CSC is a research prototype for inspecting a small, declared set of alternative
actions without letting those alternatives change the authoritative system.
At a decision point, CSC records a state anchor, commits exactly one production
action, then evaluates a same-action mirror and non-actuating alternatives in
separate branches. It accepts a comparison only when the returned evidence is
complete and traceable. Otherwise it abstains.

The repository has two working views of that idea:

- **Traffic research:** a SUMO-based case study of signal alternatives. It is
  used to measure alternative-action prediction and ranking error.
- **Cloud-service demonstration:** a bounded HTTP queueing service whose
  replica-count alternatives are evaluated in isolated jobs while the
  authoritative service continues serving requests.

Production is authoritative only in the declared test environment. A mirror is
not a factual counterfactual, and an alternative is never allowed to actuate
the production service.

## What has been implemented

- A branch runtime with production, mirror, and alternative-action paths;
  state, request, image, and result provenance; bounded worker handling; and a
  fail-closed comparison boundary.
- A local Docker faculty demo, including a browser console and an injected
  worker-failure path. Incomplete shadow evidence produces `ABSTAIN` rather
  than an action.
- A Kubernetes/OCI demonstration path with digest-pinned images, restricted
  worker jobs, explicit namespace ownership, readiness checks, and preserved
  result manifests.
- SUMO experiments that improved alternative-action ranking on development
  data using a combined lane-aware, regime-balanced residual method. This is a
  development finding; it is not yet an independent generalization claim.
- An external single-node OCI run that kept a two-replica authoritative service
  available during bounded CSC evaluation and correctly refused a comparison
  after an injected branch failure.

The current cloud model is deliberately **not** allowed to recommend scaling:
an in-cluster measurement found that its preferred replica count disagreed with
the measured cost-aware best count. Advice remains `ABSTAIN` until a
cloud-specific calibration and prospective evaluation justify anything else.

## What CSC does not claim

CSC is not a production controller, a physical traffic system, or a general
cloud autoscaler. The external deployment is a bounded single-node cloud
observation, not an SLA, multi-node resilience study, or a proof of safe
counterfactual advice. The traffic findings are simulator-defined, not field
traffic outcomes. Automatic policy promotion and learning remain blocked.

Current evidence and limits are recorded in
[research/RESEARCH_STATUS.md](research/RESEARCH_STATUS.md) and
[research/CLAIM_EVIDENCE_MATRIX.md](research/CLAIM_EVIDENCE_MATRIX.md).

## Quick local faculty demo

### Prerequisites

- Python 3.11 or later
- Docker Desktop with Docker Compose available
- Port `8765` free on the local machine

From the repository root:

```powershell
python -m experiments.faculty_demo up --build
python -m experiments.faculty_demo run --mode docker
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). The console shows the
authoritative plan, state anchor, mirror and alternatives, evidence, predicted
utilities, and the resulting abstention. Each execution writes a new,
hash-manifested directory under `results/csc-faculty-*/`.

To show the failure boundary, run:

```powershell
python -m experiments.faculty_demo run --mode docker --fault
```

One alternative then fails on purpose. The intended result is an incomplete
comparison and `ABSTAIN`, while the production service still responds before
and after the shadow work.

Clean up containers and the local demo namespace when finished:

```powershell
python -m experiments.faculty_demo down
```

For a short presentation script, use
[deployments/FACULTY_DEMO.md](deployments/FACULTY_DEMO.md). The external-cloud
operator script is in
[research/operational/FACULTY_DEMO_RUN_CARD_20261202.md](research/operational/FACULTY_DEMO_RUN_CARD_20261202.md).

## Optional Kubernetes and OCI demonstration

The Docker Desktop Kubernetes route uses the same branch code in restricted
Jobs:

```powershell
python -m experiments.faculty_demo run --mode kubernetes
python -m experiments.faculty_demo run --mode kubernetes --fault
```

Remote execution requires a kubeconfig context you control and an already
published, digest-pinned image. Never commit kubeconfigs, SSH keys, registry
tokens, or result archives.

```powershell
$env:KUBECONFIG = "C:\path\to\your-kubeconfig.yaml"
$image = "ghcr.io/<owner>/csc-faculty@sha256:<image-digest>"
kubectl --context <your-context> get nodes
python -m experiments.faculty_demo cloud --scenario live `
  --context <your-context> --image $image --request-id TEAM-DEMO-001
```

The `cloud` command checks the frozen run specification and source hashes
before it changes the cluster. It creates a fresh result directory and refuses
to issue cloud advice. Do not use it as an autoscaler.

## Reproduce the focused checks

The core runtime uses the standard library. Run the focused cloud/demo checks
after changing those components:

```powershell
python -m unittest tests.test_cloud_replica_ranking tests.test_faculty_demo tests.test_cloud_pilot
```

The wider test suite is available with:

```powershell
python -m unittest discover -s tests -v
```

## Repository guide

| Path | Contents |
|---|---|
| `csc/` | Branch runtime, authority boundary, worker lifecycle, cloud service model, and demo code |
| `experiments/` | Reproducible studies, analyses, cloud runners, and deterministic result checks |
| `deployments/` | Docker, Kubernetes, console, and demo instructions |
| `tests/` | Focused runtime, provenance, failure, and experiment tests |
| `research/` | Current research status, protocols, paper source, and claim evidence |
| `results/` | Local immutable run archives; intentionally excluded from Git |

Read [AGENTS.md](AGENTS.md) before changing research code or interpreting
results. Historical archives are evidence, not generated examples: create a
new result directory for every new run and never overwrite an old one.

## Evidence available to presenters

The latest external-cloud records are intentionally local result archives, not
Git payloads: `csc-faculty-cloud-normal-d163bff43b`,
`csc-faculty-cloud-fault-15bde1363f`, and
`csc-cloud-replica-ranking-1af311d5f7`. Their methods, outcomes, and limits are
summarized in [research/operational/STATUS.md](research/operational/STATUS.md).
Ask the project owner for the archived evidence bundle when a presentation needs
the raw manifests and per-request records.
