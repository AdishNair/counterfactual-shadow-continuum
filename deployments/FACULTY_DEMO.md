# CSC faculty demonstration

The demo runs the existing CSC cloud queueing model over one bounded decision.
The authoritative lab process commits a two-replica plan through CSC's actuator
gateway. A mirror and two alternatives receive the same anchored state and
workload. Their workers return estimated utility in model cost units. The
coordinator validates provenance and computes each advantage against the mirror.
Cloud calibration is unavailable, so the advisor withholds recommendations.

The production container also runs CSC's bounded CPU-work HTTP service. The
console container sends real requests to that service before and after shadow
execution and verifies response identity and digest. This is a service
continuity check. The replica alternatives are software-world simulations.
The SUMO research view reports verified archived traffic experiments.

## Launch

Use the repository root with Python, Docker Desktop and Docker Compose. The
build uses the public multi-architecture `python:3.14-slim` base and runs as
UID/GID 10001. Each run records its built image ID. The console listens on
loopback at **http://127.0.0.1:8765**.

```powershell
python -m experiments.faculty_demo up --build
python -m experiments.faculty_demo run --mode docker
```

### Fixed workload preview

Packet 1 fixes the cloud workload before collection. This command reads
`research/operational/faculty-demo-run-spec-20261202-v1.json`, verifies the
three frozen source hashes, and prints the validated specification plus the
materialized five warm-up and thirty measured request records. It runs no
Docker or Kubernetes command and writes no results:

```powershell
python -m experiments.faculty_demo spec
```

Every replica configuration replays the identical request sequence. Request
errors remain in the attempted denominator. Queue utility is recorded as a
separately labeled model objective with its own units.

For Kubernetes, enable the existing Docker Desktop cluster. The launcher
imports the built image into the existing `desktop-worker` node and creates
Jobs in its own `csc-faculty` namespace. Each worker runs the real CSC
branch entry point as non-root. The manifest disables service-account token
mounting and requests a deny-all network policy. Cluster credentials stay
with the host launcher. The console reads projected observations through a
read-only bind mount.

```powershell
python -m experiments.faculty_demo run --mode kubernetes
python -m experiments.faculty_demo run --mode kubernetes --fault
kubectl --context docker-desktop -n csc-faculty get jobs,pods
```

### Remote cluster

Remote execution is explicit and requires a `kubeconfig` context that already
targets the cluster plus an image reference already published to a registry.
The image must be digest-pinned with `@sha256:<64 lowercase hex>`; local tags
such as `csc-faculty:local-...` are rejected before any resource is applied.
The launcher validates the named context, applies the same namespaced manifest,
and injects the supplied image into each runtime Job. The authoritative
production and console services still run in the local Compose stack; only the
disposable worker Jobs move to the remote cluster. It does not build, tag, push,
log in, import, or copy images, and it does not select `desktop-worker`.

```powershell
python -m experiments.faculty_demo run --mode kubernetes `
  --context my-cluster-context `
  --image registry.example.com/csc/faculty@sha256:<64 lowercase hex>
python -m experiments.faculty_demo down --context my-cluster-context
```

#### Publishing a portable worker image

The worker image targets `python:3.14-slim`, so it can be built for the remote
cluster's architecture. The command below builds both platforms and pushes to
GHCR; replace `<owner>`, run `docker login ghcr.io` yourself, and keep no
credentials in the repository. Drop `linux/amd64` if the cluster is arm64 only.

```powershell
docker buildx build --platform linux/amd64,linux/arm64 `
  -t ghcr.io/<owner>/csc-faculty:20261119 `
  -f deployments/Dockerfile.faculty --push .
docker buildx imagetools inspect ghcr.io/<owner>/csc-faculty:20261119
```

`imagetools inspect` prints the manifest digest. The remote runner only accepts
a digest-pinned reference, so pass the emitted digest:

```powershell
python -m experiments.faculty_demo run --mode kubernetes `
  --context my-cluster-context `
  --image ghcr.io/<owner>/csc-faculty@sha256:<emitted digest, 64 lowercase hex>
```

The namespace ownership guard, restricted pod security, `shadow` service
account with no mounted token, deny-all network policy, non-actuating worker
semantics, result sealing, and cleanup remain in force. The operator must
ensure the cluster can pull the digest-pinned image and that the context has
permission to manage the `csc-faculty` namespace. Successful local tests and
manifest preparation are not deployment validation; a remote run is only
observed when it is actually executed against a reachable context.

### Frozen OCI execution contract

The `cloud` command is the recorded external-environment path. It validates
the fixed run specification, context, digest-pinned image, and frozen source
hashes before cluster mutation. It keeps an operator-owned two-replica
authoritative HTTP service in `csc-faculty-live`; only the mirror and two
alternative branches run as isolated Jobs in `csc-faculty`. Normal and
rehearsal scenarios also run the identical 5+30 HTTP sequence at 1, 2 and 3
reference replicas in a disposable `csc-faculty-reference` namespace.

```powershell
$image = "ghcr.io/adishnair/csc-faculty@sha256:321de5d66bb44343aef3cb42e63804a675fcf0ea0bd782037fba86395c6d9caf"
python -m experiments.faculty_demo cloud --scenario rehearsal --context csc-oci --image $image
python -m experiments.faculty_demo cloud --scenario normal --context csc-oci --image $image
python -m experiments.faculty_demo cloud --scenario fault --context csc-oci --image $image
python -m experiments.faculty_demo cloud --scenario live --context csc-oci --image $image --request-id FACULTY-SUPPLIED-ID
```

Each invocation creates a new `results/csc-faculty-cloud-*` archive and never
overwrites an earlier run. The archive contains requested and runtime image
identity, Kubernetes object identity, ready replica counts, every HTTP attempt
(including errors), before/after production probes, branch evidence,
comparison/refusal, cleanup outcome, and a hash manifest. The observed HTTP
trials establish bounded execution and measured latency/availability on this
specific external single-node OCI environment. They do **not** establish a
general cloud SLA, multi-node resilience, or counterfactual accuracy. Queue
utility remains a separately labelled model quantity. Advice remains
`ABSTAIN` because no cloud-domain reliability calibration has been validated.

Use `python -m experiments.faculty_demo status` to refresh Docker and
Kubernetes observations outside a run. The page polls the latest backend
projection and shows its timestamp. The launcher writes a unique
`results/csc-faculty-*/` directory per execution with worker output,
comparison, visible events, and a hash manifest.

## Six-minute walkthrough

| Time | Presenter action | Audience sees and can verify |
|---|---|---|
| 0:00–0:45 | Open Overview after startup | Real Compose service health and container IDs. Use `docker ps --filter label=com.docker.compose.project=csc-faculty` to match them. |
| 0:45–1:45 | Run the Docker scenario and open Decisions | One authoritative plan, an anchor ID, a watermark, and one mirror plus two alternatives. Open the run directory to see the bound worker requests and returned evidence. |
| 1:45–2:45 | Open Comparison and Reliability | Real model utilities, advantages relative to the mirror, and explicit abstention. The production export before comparison matches the later read from the production container. |
| 2:45–4:00 | Run the Kubernetes scenario and open Infrastructure | Actual Job and Pod names, scheduling events, terminal states, and node names. Match one branch to its Job and Pod using the recorded IDs. |
| 4:00–5:00 | Run the isolated Kubernetes fault | A disposable alternative exits with an injected error. The evidence set becomes incomplete, CSC abstains, and the authoritative export and real HTTP probe still pass. |
| 5:00–6:00 | Open Research | The verified SUMO ranking comparison, independent versus development labels, and observed harmful advice. Explain the different cloud and traffic evidence scopes. |

## Questions

- **What does Kubernetes add?** It schedules and accounts for disposable CSC
  Jobs and their Pods. The Docker mode runs the same branch code in Compose
  containers.
- **What is simulated?** A FIFO cloud queue with replica capacity, service
  work and delayed scale changes. Utility combines modeled delay, queue,
  rejections, SLO violations and replica time.
- **What does production authority mean here?** The lab production process
  owns the actuator capability and commits one token-bound plan. Workers
  receive input state and workload, with only a virtual actuator.
- **What happens if a worker fails?** The run exposes the failed workload.
  Incomplete evidence causes abstention and no alternate plan is applied.
- **What is the difference between a prediction and a reference outcome?**
  Cloud branch values come from an approximate model. The archived SUMO
  references come from simulator-defined rollouts of legal alternatives.
- **Can advice cause harm?** The independently evaluated SUMO gate produced
  one harmful recommendation among 18. The cloud demo uses abstention
  because it lacks cloud-specific calibration.
- **How can faculty audit the dashboard?** Match the displayed IDs to Docker
  and Kubernetes output and inspect the run's worker logs and hash manifest.

## Troubleshooting and cleanup

- On startup failure, run `docker compose -f deployments/faculty-compose.yaml`
  through the launcher or inspect the matching containers with `docker logs`.
  Check that port 8765 is available and the `python:3.14-slim` base can be
  pulled.
- Kubernetes requires the `docker-desktop` context and the existing
  `desktop-worker` node. Inspect `kubectl get nodes` and Pod events if a Job
  cannot schedule. The launcher refuses a namespace bearing a different owner.
- Run `python -m experiments.faculty_demo down` to remove the demo Compose
  project and its labeled namespace. Archived results remain on disk.

Docker Desktop runs on one physical host. The walkthrough demonstrates
orchestration and failure accounting within the declared setup.

## Verified runs

- [Docker normal decision](../results/csc-faculty-5a365eefd2/demo.json) completed
  three worker containers and admitted all three estimates.
- [Kubernetes normal decision](../results/csc-faculty-832fc4547e/demo.json)
  completed three Jobs, including a same-action mirror. Estimated utility
  matched the Docker run for all three actions.
- [Kubernetes fault](../results/csc-faculty-3d26f7b4de/demo.json) observed a
  failed alternative Pod and withheld advice on incomplete evidence.
  Production export comparison and the two real service probes passed in all
  three runs. The worker Pods used the dedicated `shadow` account without a
  mounted account token, and the account was denied deployment patch access.
- The [browser check](../results/csc-faculty-browser-20261119-v5/verification.json)
  exercised the live API, Kubernetes failure view, historical decision
  inspection, model comparison, research view, and mobile-width layout.
