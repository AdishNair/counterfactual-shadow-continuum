# CSC external-cloud faculty demo run card

Status: recorded fallback ready; live run requires a faculty-supplied request ID.

## Before the room

```powershell
$env:KUBECONFIG="$env:USERPROFILE\.kube\csc-oci.yaml"
$image="ghcr.io/adishnair/csc-faculty@sha256:321de5d66bb44343aef3cb42e63804a675fcf0ea0bd782037fba86395c6d9caf"
kubectl --context csc-oci get nodes
kubectl --context csc-oci -n csc-faculty-live get deploy,pods
```

Expected: `adishs-vnic` is Ready and `authoritative` is 2/2 Ready. Do not run
`down`; it removes the owned demo namespaces.

## Eight-minute sequence

1. **0:00--1:00 — Question.** “Can we inspect a proposed replica change while
   the service keeps serving?” State that production is the only authoritative
   branch and alternatives cannot actuate.
2. **1:00--2:00 — External environment.** Show the OCI ARM node and the pinned
   image above. Show the authoritative deployment at 2/2 replicas.
3. **2:00--3:30 — Faculty request.** Ask for a fresh ASCII identifier (maximum
   80 characters; letters, digits, `-`, `_`, or `.` are safest), then run:

   ```powershell
   python -m experiments.faculty_demo cloud --scenario live --context csc-oci --image $image --request-id THEIR-ID
   ```

   Open the printed result directory. In `service-before.json`, match their ID,
   response digest, pod instance, `production` branch, decision ID, and two
   ready replicas.
4. **3:30--4:45 — Alternatives.** In `prepared.json` show one production, one
   mirror and two alternatives. In `worker-results.json` show isolated remote
   Jobs. In `comparison.json` show predicted utilities. In `demo.json` show
   `ABSTAIN`: cloud advice is not calibrated.
5. **4:45--5:45 — Observed reference.** Open
   `results/csc-faculty-cloud-normal-d163bff43b/reference-results.json`: 30/30
   measured requests succeeded at each configured count; p95 was 573 ms (1),
   517 ms (2), and 538 ms (3). Say explicitly that service port-forward selected
   one backend pod, so this is execution evidence, not a replica-scaling result.
   Then open `results/csc-cloud-replica-ranking-1af311d5f7/result.json`: an
   in-cluster workload did reach all configured backends, but the queue model's
   best action (`replicas-3`) disagreed with the measured cost-aware best
   (`replicas-1`). This is the reason cloud advice stays ABSTAIN.
6. **5:45--6:45 — Failure boundary.** Open
   `results/csc-faculty-cloud-fault-15bde1363f/`: one alternative crashed,
   comparison refused with `missing worker evidence`, advice remained ABSTAIN,
   and before/after production requests succeeded at 2/2 replicas.
7. **6:45--8:00 — Research result and limits.** The independent SUMO study
   reduced mean top-action regret by 0.549 vehicles/window, paired 95% bootstrap
   interval [0.264, 0.853]. The fixed gate advised in 18/72 windows and one was
   harmful. This supports an empirical simulator case study, not a physical
   traffic claim or formal safety guarantee.

## Network-outage fallback

Use the two immutable directories named above and label them **recorded replay**.
Verify each `manifest.json` says `passed`. Do not describe a replay as a live run.
