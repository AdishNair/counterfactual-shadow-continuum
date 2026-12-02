# Operational implementation status

## External authoritative-service update (2026-12-02)

The fixed OCI execution cycle is complete except for the in-room live request.
`results/csc-faculty-cloud-normal-d163bff43b/` is a passed, hash-verified run:
the external authoritative service stayed at two Ready replicas, all three
isolated branches completed, comparison completed, before/after production
requests succeeded, and the advisor abstained. The configured 1/2/3-replica
reference trials each completed 30/30 measured requests with p95 573/517/538 ms.
All responses came from one backend selected by Kubernetes service
port-forward, so these observations do not establish replica-scaling benefit.

`results/csc-faculty-cloud-fault-15bde1363f/` is a passed, hash-verified failure
boundary: one alternative crashed, comparison refused missing evidence,
production requests still succeeded, and the same authoritative Deployment UID
remained 2/2 Ready. The first rehearsal
`results/csc-faculty-cloud-rehearsal-dfbad6767d/` preserves the diagnosed reused
port-forward failure (90/90 measured timeouts); the recorded run used one owned
short-lived tunnel per attempt. The interactive Decision Studio is the current
presentation entry point; these archives remain the source of external-run evidence.

This is an external single-node implementation observation, not a multi-node
resilience, production SLA, physical cloud-scaling, or calibrated-advice claim.

## In-cluster cloud ranking follow-up (2026-12-02)

`results/csc-cloud-replica-ranking-1af311d5f7/` is a separate frozen,
hash-verified campaign that corrects the host-port-forward limitation. A
disposable in-cluster load-generator Job sent the same 30 measured requests
through a ClusterIP Service at one, two and three ready replicas. Responses
were observed from 1/2/3 distinct backend pods respectively, with zero request
errors. Under the predeclared measured cost-aware objective
`-(errors + 0.1 * replica_seconds)`, one replica ranked best; CSC's queue
model ranked three replicas best. This is one bounded external observation of
model--reference disagreement, not a statistical scaling conclusion. It is
valuable negative evidence: the current cloud model is not calibrated for this
service objective, so automatic scaling remains prohibited and advice must
remain ABSTAIN.

## Current external-cloud update (2026-12-02)

The remote-worker extension has now been exercised on an external, single-node
Oracle Cloud k3s installation. `results/csc-faculty-403339c09a/` records a
passed, hash-verified normal run with three pinned-image worker Jobs; the
authoritative faculty service remained local. `results/csc-faculty-f0a0db8c5c/`
records a passed, hash-verified injected failure: missing worker evidence caused
a comparison error rather than advice or actuation. This is O4-style bounded
remote worker evidence, not O6 operational deployment. It does not establish a
managed/multi-node cluster, real operating workload, sustained load, or remote
authoritative-service control. See `CLAUDE_CURRENT_STATUS_20261202.md` for the
current handoff and explicit limitations.

Cross-domain scientific closure (2026-11-12): the separate local architecture
campaign completed 324 matched J1/cloud queueing runs, a new 10,000-epoch study,
and bounded Docker quota probes. Its verdict is INCONCLUSIVE; source/evidence
boundaries and the compiled IEEE manuscript are in
`CSC_SCIENTIFIC_DECISION.md`. These software/quota experiments do not establish
the O6 named-site operational gate or physical cloud scaling. Earlier O4/O5
observations below remain scoped to their original implementations.

Status: O4 controlled Docker Desktop Kubernetes demonstration and O5 independent
SUMO reference evaluation completed, 2026-11-11. No physical operational or TRL 7 claim.
Question: establish reproducible actual service outcomes before model comparisons.

## Completed
- O1: `experiments/cloud_observe.py` records bounded HTTP GET outcomes.
- `python -m unittest tests.test_cloud_observe -v`: 5 tests PASS, 1.616 seconds,
  first run. Tests cover success/artifact hashes, errors/redirects, truncation,
  deadlines, invalid input and overwrite rejection. No external service contacted.
- OpenCode v2.2.6: `opencode plugin list` now reports Ponytail 5.3.3.
  The earlier unversioned configuration entry did not register an active plugin.
- `experiments/run_operational_agent.py` provides task attachment, deadline,
  process termination, logs, source hashes, and unique result directories.
  Dry-run command validated. Model execution is a separate action; this does not
  claim an OpenCode-generated implementation or a tested live timeout.
- `python -m unittest tests.test_operational_agent -v`: 3 tests PASS, first run.
  Covers dry-run no-launch, task-path boundary, and archived nonzero exit without retries.
- Existing Gate B/7 work remains intact and uncommitted.
- O2: bounded CPU work service implemented in `csc/cloud_pilot.py`.
  `python -m unittest tests.test_cloud_pilot -v`: 4 tests PASS in 0.603 seconds,
  first run. No repair. It is not deployed.
- Pilot image built as
  `csc-cloud-pilot@sha256:81d319e6beadcb380609101505c23ccb4758a5aef4cc326fdcb0608e85a52ac4`.
  Docker work smoke returned HTTP success, branch `production`, 1000 iterations
  and a 64-character digest. The immediate health request raced startup and
  closed the connection, so health readiness is not verified by that smoke.
- O3: finite comparison coordinator implemented in
  `csc/cloud_pilot_coordinator.py`. It sends the same deterministic request to
  production, mirror and two isolated alternatives, retains row-local failures,
  and emits JSONL plus a final summary.
  `python -m unittest tests.test_cloud_pilot_coordinator -v`: 5 tests PASS in
  10.222 seconds. This acceptance command was run once by the implementation
  agent and once by the orchestrator while resuming the task; both passed.
- The post-O3 image is frozen as
  `csc-cloud-pilot@sha256:89e730490850154832e4879f0b482f73f591fdf46fddb9d006b8a01944d35d1b`.
  It is distinct from the interim O2 image and from all Gate B identities.
- O4 deployment artifacts are implemented in `deployments/cloud_pilot.yaml`
  and `experiments/cloud_pilot_k8s.py`. The manifest pins the image with
  `imagePullPolicy: Never`, separates credentials, applies security/resource
  limits and logical placement, and includes bounded NetworkPolicies and a
  finite coordinator Job. The runner refuses an unexpected context, node set,
  image set or existing namespace; captures evidence; and performs bounded
  cleanup.
- `python -m unittest tests.test_cloud_pilot_k8s -v`: 6 tests PASS in 0.165
  seconds, first run, no repair. Kubernetes calls were mocked.

## O4 executed evidence (2026-11-11)

- Evidence: `results/o4-prerequisites-20261111T123223-abdc904b/`.
  `derived-v2/o4-verification.json` records the bounded findings; source snapshots,
  raw observations, both attempts, deterministic input reconstruction and artifact
  hashes are retained. `verify_evidence_v2.py` checks those measurements; the first
  analysis stopped on an absent empty-output file and its disposition is preserved.
- The linux/amd64-only Docker archive retained child manifest `f843bbd8...`, not
  the frozen OCI index. A full export retained the exact original index
  `89e730490850154832e4879f0b482f73f591fdf46fddb9d006b8a01944d35d1b`
  and attestation. Every archive blob hash was verified. Archive SHA-256:
  `3e96449e81a9aa6731c63f6a8702e0565b9affe95e771047c40d14db28f5f7ed`.
  Direct containerd imports preserved that identity on all three nodes; CRI
  resolution and deployment preflight passed. Node archive copies were removed;
  host archives remain outside the repository. No image rebuild or cluster change.
- Attempt 01 executed 120 successful requests but failed runner validation:
  containerd returned the canonical `docker.io/library/` prefix. Its evidence and
  failed status remain unchanged; cleanup passed. The validator now accepts only
  the original or exact canonical repository reference with the frozen digest.
  Wrong repositories and changed digests remain rejected. Targeted Kubernetes
  suite: **7 tests PASS in 0.142s**, exit 0. Existing 5-test coordinator evidence
  is reused for unchanged application bytes matching the freeze hashes below.
- Attempt 02: runner exit **0**, runtime validation **PASS**, cleanup **PASS**.
  Eight workload pods were Ready; production's two replicas ran on
  `desktop-worker`, six model replicas on `desktop-worker2`, and the finite Job
  on `desktop-control-plane`. All nine pod image IDs matched the frozen index;
  all restart counts were zero. Namespace absence was independently captured.
- Thirty deterministic comparison groups produced **120/120 successful HTTP
  requests**, zero errors, missing records, identity mismatches or digest
  mismatches. Every group's four results matched its reconstructed input hash
  and expected digest. Median/p95 milliseconds: production **10.330/14.316**,
  mirror **10.427/13.076**, low **10.182/13.837**, high **10.149/14.125**.
  These are descriptive single-run observations, not causal replica benefits.
- NetworkPolicy runtime observations: permitted coordinator-to-production work
  requests returned HTTP 200 with correct production identities; a mirror request
  to the same production Service's health endpoint timed out after two seconds;
  mirror localhost health returned HTTP 200. Applied policies and live nftables
  NFQUEUE 101 rules were captured. Installed Kindnet image
  `kindest/kindnetd:v20260528-9350166c` runs a policy controller; all three startup
  logs report policy-engine readiness. The version-specific primary source is
  <https://raw.githubusercontent.com/kubernetes-sigs/kind/9350166c/images/kindnetd/cmd/kindnetd/main.go>
  (retrieved 2026-11-11). This supports the bounded tested TCP path, not universal
  hostile containment or fail-closed controller-crash behavior (`FailOpen: true`).
- All nine live pod configurations satisfied placement, image, resource-limit,
  security-context and credential-mount checks; requests were 100m CPU/64Mi and
  limits 500m/128Mi. One mirror process additionally showed UID/GID 10001,
  zero effective capabilities, NoNewPrivs=1, seccomp mode 2, read-only root,
  no service-account token, and matching in-container application source hashes.
  Its cgroups showed CPU quota 50000/100000 and memory limit 134217728 bytes.
  Eight workload-container resource snapshots are retained. `metrics.k8s.io`
  was unavailable; no resource time series or destructive limit test is claimed.
- Replica count is the infrastructure action (2/2/1/3); all branches perform the
  same CPU-work algorithm. This fixture is not a traffic-domain action experiment
  and exposes no actuation API. Normalized response records and reconstructed
  request bodies are retained, not a packet capture. Decision D and learning/
  policy-promotion blocks remain unchanged. O4 acceptance is met in this bounded
  controlled testbed; O5/O6, external validation and TRL 7 remain unestablished.

## O5 executed evidence (2026-11-11)

`research/operational/O5_SUMO_PROTOCOL.md` defines the frozen experiment;
`research/cycle7/o5/frozen-protocol.json` pins source, simulator and held-out seeds.
SUMO/TraCI and data packages 1.28.0 were installed into an isolated environment
outside the repository; both large wheels were verified against PyPI SHA-256.
No Kubernetes configuration or O4 workload was changed.

Nine adapter/analysis tests and ten core regression checks passed. Development
diagnosis replaced unsafe sequential in-process state loading with full reloads,
and validated a persistent bound signal program using runtime readback. Failed
and invalid smokes remain archived. The accepted real smoke covered six modes;
additional development smoke covered all six scenarios at both horizons.

The single confirmatory campaign at
`results/o5-sumo-evaluation-20261111T132947-f9fb82ac/` completed 864 mode
executions over six seed units with no failures/exclusions or paired production
trace mismatches. Alternative queue MAE was 2.029 versus persistence 3.841
vehicles; action agreement was 77.78%, with 0.235-vehicle simulation-derived
regret. Restricted-demand and horizon/mismatch negatives are retained. Exact
analysis and generated manuscript assets are indexed in
`research/cycle7/o5/paper-export.json`. The existing IEEE paper has matching
methods, results, tables, figure and citations. Decision D and blocked learning
remain unchanged; independent simulation is not physical counterfactual truth.

## Limits

Gate B architecture follow-up (2026-11-11), separate from completed O4/O5:
`results/gateb-followup-20261111T094758Z-5d8f70e4/` records a source-frozen
Redis/NATS deployment. A6/A7/A8/A12/A14 PASS; A13 INCONCLUSIVE and PID NOT TESTED.
The bounded memory pod was OOMKilled but its observer/counters were lost.
All three disposable namespaces were removed. No O4/O5 rerun, cluster restart,
node change, learning/promotion or TRL upgrade occurred. The existing paper now
contains separate original/follow-up findings and a focused Humanize edit;
its new 12-page generic IEEE build does not establish venue submission readiness.

Requested O6 publication finalization (2026-11-11): canonical IEEE PDF compiled
and visually checked on all 10 pages; frozen O5 metrics independently
reconstructed, denominators/baseline scope clarified, and font/table issues
corrected. Evidence and private artifact package are under
`results/o6-publication-20261111T140316-29ee0cef/`. No SUMO campaign, O4
deployment or unchanged passing suite was rerun. No target was selected or
submission made. Named-author review and conference-specific compliance remain,
including ITSC 2027's prohibition on substantive LLM-generated manuscripts.
This publication task is distinct from the operational O6 named-site gate;
no operational deployment or TRL upgrade is claimed.
HTTP latency currently includes observer subprocess startup and body read. It is
end-to-end probe latency, not server processing time. The recorder is not yet wired
into CSC branch evaluation. A local fixture is not a cloud deployment.
Ponytail registration is verified; model-session injection is not yet independently observed.
The runner bounds client execution, not arbitrary remote jobs a model might start.
Tasks must prohibit detached processes; timed-out sessions require inspection of
any explicitly created resources. Acceptance-run limits are agent instructions,
not a security sandbox or a tool-call interceptor.

## Selected testbed
Docker Desktop Kubernetes was used for O2-O4; O5 uses local SUMO for independent
traffic-reference evaluation. The infrastructure pilot uses a bounded CPU
work API because replica-count decisions have direct, measurable effects on its
latency, throughput and queueing. The API is infrastructure workload, not the CSC
application domain. Production, mirror and alternatives receive the same declared
request schedule in isolated services. This supports a controlled relevant-environment
study on one physical host; it does not support public-cloud, multi-host or TRL 7 claims.
Docker Desktop reports 12 CPUs and 8,131,809,280 bytes assigned memory. Kubernetes
mode is `kind`, with three logical nodes at v1.36.1 on one physical Windows/WSL2
host. The O4 runs above used context `docker-desktop`, containerd 2.3.1 and Kindnet;
the pilot namespace was removed after each attempt.

Relevant source state at image freeze uses base HEAD
`b3d2a390590069d2528f1ad8329582c094c98bb4` plus uncommitted files with SHA-256:
- `csc/cloud_pilot.py`: `a52213a16a815d7848d61d5e10de485268a1f6a6c6e5c83e8865d89cb154697b`
- `csc/cloud_pilot_coordinator.py`: `dc268c1086b905972a7ff38b8e6e3ce92bdde739ee0f65aeb238c79accf135a3`
- `Dockerfile`: `2b338317564d961a8d0010d9fdba61d29670513ba014a551de3d6757c42f5242`
- `deployments/cloud_pilot.yaml`: `99ea502f68822024df8ce7cdd532e37bd33a89db7ba0424f3ba1999eeeb7e0cb`
- `experiments/cloud_pilot_k8s.py`: `66e2f8e7332fb3cdce6769c5f63e1c063abd42585f58d2dc08c8aa5f9ef37286`

## Next task
O4 and O5 are complete within their declared scopes. No further unchanged
deployment, test or experiment rerun is required. Physical/operational validation
and any prospective trust gate require separate authorization and protocols.

## Run the harness
Preview only:
`python -m experiments.run_operational_agent --task research/operational/O1_HTTP_OBSERVER.md`

Execute an assigned task once:
`python -m experiments.run_operational_agent --task research/operational/O1_HTTP_OBSERVER.md --execute --timeout 900`

O1 is already completed; do not execute that example to repeat the work. Create the
next scoped task packet first. Logs go into a new `results/operational-agent/` directory.

## Cleanup
Five obsolete, generated Site upload archives were removed from
`csc-demo/`. They are tracked in the separate Site Git repository and can be
recovered from its history. Latest v6 package is retained. No research evidence,
source, registry images, `research.zip`, or frozen Gate B OCI archive is selected.
See `CLEANUP.md` for the exact paths and hashes.
