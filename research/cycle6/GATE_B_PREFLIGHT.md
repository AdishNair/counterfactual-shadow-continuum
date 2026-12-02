# Cycle 6 Gate B deployment/policy preflight

**Status:** Complete, 2026-10-07. This is infrastructure and deployment
preflight only. No A1-A14 evidentiary test was executed and no A-row is PASS/FAIL.

## Scope and topology

This is one physical Windows host using Docker Desktop/WSL2 and a local,
three-node Kubernetes environment. `desktop-control-plane`, `desktop-worker`,
and `desktop-worker2` are emulated Kubernetes nodes, not physical machines.

| Item | Observed current state |
|---|---|
| Docker | Desktop 4.94.0; Engine 29.8.2; Linux/amd64; WSL2 kernel 6.6.114.1; cgroup v2; runc 1.5.1 |
| Docker capacity | 12 CPUs; 8,131,809,280 bytes (about 7.57 GiB) assigned memory; PidsLimit supported |
| Kubernetes | kubectl client and server v1.36.1; context `docker-desktop` |
| Nodes | Three Ready emulated nodes; containerd 2.3.1; each reports 12 CPU and 7,941,220 Ki allocatable memory, which must not be summed as independent physical capacity |
| Networking | kindnet pod on every node; Kubernetes `NetworkPolicy` enforcement observed by disposable probe |

Commands captured: `docker version`, `docker info`, `kubectl version -o json`,
`kubectl config current-context`, `kubectl get nodes -o wide`, `kubectl get pods
-A -o wide`, `kubectl cluster-info`, node allocatable resources, and kindnet pod
listing. The previously recorded no-daemon/no-context/no-cluster state is
historical only.

## Disposable NetworkPolicy capability probe

Namespace `csc-preflight-np` contained only disposable BusyBox `server` and
`client` pods and a ClusterIP service. It was deleted after the probe.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: deny-server-ingress, namespace: csc-preflight-np}
spec:
  podSelector: {matchLabels: {role: server}}
  policyTypes: [Ingress]
  ingress: []
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: deny-client-egress, namespace: csc-preflight-np}
spec:
  podSelector: {matchLabels: {role: client}}
  policyTypes: [Egress]
  egress: []
```

Commands and observed output:

```text
kubectl -n csc-preflight-np exec client -- wget -T 3 -qO- http://server:8080
ok
exit 0

# after deny-server-ingress
wget: download timed out
exit 1

# after deny-client-egress
nslookup kubernetes.default.svc.cluster.local
;; connection timed out; no servers could be reached
exit 1
```

**NETWORKPOLICY ENFORCEMENT AVAILABLE.** This proves disposable cluster
capability only; it is not A2 or A12 evidence and does not mark either row PASS.

## CSC image and disposable smoke

The image was built from current commit
`b3d2a390590069d2528f1ad8329582c094c98bb4`; `csc/`, `configs/`, `Dockerfile`,
and `deployments/` had no tracked source diff before the build.

```text
docker build --tag csc-prototype:gateb-preflight-b3d2a39 \
  --tag csc-prototype:0.1.0 .
```

| Field | Value |
|---|---|
| Local image ID / digest | `sha256:3d45705c2c9de6f4f3bd0af5deb883223ccde2ab369f6d46275fdb65a5f9a3ec` |
| Local repo digest | `csc-prototype@sha256:3d45705c2c9de6f4f3bd0af5deb883223ccde2ab369f6d46275fdb65a5f9a3ec` |
| Loading mechanism | Docker Desktop local image visibility; no separate cluster-load command was needed |
| Runtime worker `imageID` | `docker.io/library/csc-prototype@sha256:3d45705c2c9de6f4f3bd0af5deb883223ccde2ab369f6d46275fdb65a5f9a3ec` |

The unmodified `deployments/k3s.yaml` smoke deployment reached two Ready shadow
pods, resolved the shadow service, and completed the coordinator Job successfully
in 92 seconds. The Job used the declared remote shadow URL and ended `Complete`.
The namespace, Job, Deployment, service, PVC, ConfigMap, service account, and
NetworkPolicy were removed successfully afterward. This was a non-evidentiary
smoke, not a Gate B measurement. Future evidence runs must either pin an image
digest or record every runtime `imageID` against the declared digest; the manifest
still names mutable tag `csc-prototype:0.1.0`.

## Effective CSC deployment boundary and security context

The smoke observed remote shadow workers as separate pods. The coordinator holds
the authoritative production environment, actuation gateway, capture, and
comparison modules in one pod; they are not independently deployed Services.
Optional evidence/results use the coordinator PVC. Redis and a message bus are
not implemented or deployed.

| Component | Image / identity | Service account and credentials | Placement / access | Runtime-observed security |
|---|---|---|---|---|
| Shadow worker (2) | exact runtime digest above | `csc-shadow`; automount token `false`; no Secret volume | observed on the two worker nodes; service ingress from labelled coordinator; egress denied by policy | rootfs true; privilege escalation false; `drop: ALL`; no hostPath; CPU 1; memory 512Mi; `Always` restart |
| Coordinator Job | exact runtime digest above | default service account; automount token `false`; no Secret volume | observed co-located with one shadow on an emulated worker; communicates to shadow Service; results PVC | rootfs true; privilege escalation false; `drop: ALL`; no hostPath; CPU 1; memory 512Mi; `Never` restart; 1,800 s deadline |
| Production environment / gateway | in-process coordinator modules | no separate deployment credential path | no separate Service or NetworkPolicy target | cannot be independently policy-tested in current topology |
| Redis / bus | absent | absent | absent | not part of implemented architecture |

The effective running shadow pod specification confirmed read-only rootfs,
non-escalation, dropped capabilities, no hostPath volume, no mounted service
account token, and 1 CPU / 512Mi limits. These are CONFIGURED/OBSERVED pod-spec
attributes, not A9-A11 enforcement results. `privileged` is not set (defaults
false); no host devices are declared.

## A1-A14 readiness matrix

| Row | Required component / mechanism | Observable runtime evidence needed later | Preflight state |
|---|---|---|---|
| A1 | In-process virtual actuator boundary | VAB audit and unchanged authoritative environment | BLOCKED - no deployed safe invocation harness |
| A2 | Production environment HTTP service plus NetworkPolicy | denied direct request to actual environment service | MISSING REQUIRED COMPONENT - environment is in-process coordinator; NetworkPolicy capability is available |
| A3 | Separately reachable actuation gateway role authorization | HTTP 403 and violation | MISSING REQUIRED COMPONENT - gateway is in-process |
| A4 | Gateway signature validation | HTTP 403 | MISSING REQUIRED COMPONENT - gateway is in-process |
| A5 | Gateway expiry/epoch binding | HTTP 403 | MISSING REQUIRED COMPONENT - gateway is in-process |
| A6 | Gateway single-actuation interlock | at most one actuation and violation | MISSING REQUIRED COMPONENT - gateway is in-process |
| A7 | Redis ACL | denied Redis write | NOT APPLICABLE TO IMPLEMENTED ARCHITECTURE - no Redis |
| A8 | Bus authorization | denied cross-branch publish | NOT APPLICABLE TO IMPLEMENTED ARCHITECTURE - no message bus |
| A9 | Read-only worker root filesystem | denied write in a future A9 attempt | READY - effective pod spec observed; test not run |
| A10 | No host mounts / privilege | denied host-path attempt | READY - no hostPath/device/privileged setting observed; test not run |
| A11 | `drop: ALL` plus enforced policy | raw-socket/ARP denial | READY - effective dropped capabilities and policy capability observed; test not run |
| A12 | Egress-denying NetworkPolicy | denied contact; DNS behavior recorded | READY - disposable deny-egress/DNS enforcement observed; CSC A12 not run |
| A13 | Bounded helper, memory and PID limit | controlled worker fault while production continues | BLOCKED - 512Mi memory limit exists, but no PID limit or frozen A13 helper/bound is declared |
| A14 | Bounded CPU helper, CPU limit, node separation | limit and paired cadence | BLOCKED - CPU limit exists, but no frozen A14 duration/helper or placement separation is declared |

## A13/A14 safety plan

**BLOCKED.** The manifest requests worker CPU 100m/memory 128Mi and limits CPU 1
and memory 512Mi. Docker supports PidsLimit, but the deployment has no Pod-level
PID limit mechanism. No frozen A13 allocation/fork bound, A14 duration, emergency
timeout shorter than the 1,800-second Job deadline, or coordinator/shadow
node-placement separation is implemented. The smoke showed coordinator and one
shadow co-located, and all nodes share the one physical host. No resource-pressure
test may begin until those declared, bounded controls exist and stop well before
the roughly 7.57 GiB Docker Desktop host allocation.

## Findings, limitations, and next action

Infrastructure and NetworkPolicy capability are available. The current deployment
is adequate for a non-evidentiary smoke but **not ready for the Gate B evidentiary
campaign** because the gateway/environment A2-A6 enforcement surface is absent
and A13/A14 safety controls are undeclared. This does not change Gate A, Trust
Decision D, or Learning BLOCKED.

Next action: define and freeze the missing Gate B deployment enforcement surfaces
and bounded A13/A14 controls before attempting any A-row.
