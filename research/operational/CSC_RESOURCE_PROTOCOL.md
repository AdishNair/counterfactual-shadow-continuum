# Independent finite resource closure protocol

Status: fixed before collection, 2026-11-12. Question: what happens over 10,000
epochs with the corrected shared runtime, and do bounded container memory/PID
limits bind while a separate host observer survives? Historical attempts remain
unchanged. This is independent evidence, not a replacement Cycle 6 identity.

## Sustained software run

One independent seed 94729, 10,000 J1 epochs, horizon six, first 500 warmup,
40-ms pacing, K=2 plus mirror, three warm workers, one-second evidence deadline.
Use the source copy from the v3 comparative freeze and a new output directory.
The driver/config/protocol are copied and hashed before execution. No retries or
replacement seed. The original Cycle 6 condition stays CLOSED NOT TESTED.

Primary descriptive outcomes: RSS and Python-current-allocation OLS slopes over
epochs 500--4999 and 5000--9999. Report bytes/epoch with all samples and no
epoch-independent confidence intervals. Secondary: complete original requested
sets; production latency/cadence; process/worker counts; queue task/byte retention;
archive growth; failures and cleanup. One run is one replication unit. No positive
finite slope is silently called a plateau; a finite plateau cannot prove indefinite
boundedness. Append-only archive growth is intentional and measured separately.

Independent parent checks GlobalMemoryStatusEx and disk every 500 ms, stops its
owned tree below 2 GiB or after 1,200 seconds, and retains partial output/reason.
The CLI uses native bounded worker/queue/transport limits. Never kill unrelated
processes or lower a threshold. Run only after the primary campaign to avoid
unaccounted competition for resources. Existing source-identical correctness
tests are reused; this is performance collection, not another software test gate.

## Bounded Docker quota probes

Use an already available image with its exact local image ID and repository
digest recorded. Two newly named disposable containers only: network disabled,
read-only filesystem, all capabilities dropped, CPU capped at 0.25 core, memory
64 MiB, swap disabled beyond that limit. No namespace, node, service or unrelated
container is modified. The external Windows driver is the observer and records
before/after cgroup-v2 files, Docker configuration, commands and exit statuses.
Container PID 1 has a finite sleep deadline; remove only driver-created containers.

Memory: an exec workload raises its own oom_score_adj to 1000, then allocates and
touches at most 128 MiB once. A small container supervisor keeps the cgroup alive
for after-event observation. Success requires memory.max=67108864, a workload
OOM termination and a positive before/after memory.events oom_kill delta observed
by the surviving host driver. This establishes the specified container quota,
not hostile containment, Kubernetes enforcement or survival of an OOMed supervisor.
No allocation is retried and no host exhaustion is attempted.

PID: set pids.max=16, attempt at most 24 short-lived sleep children, catch refusal,
and terminate/wait only those children. Success requires the actual cap, a positive
pids.events max delta and EAGAIN/refusal before 24 children. No uncontrolled fork
bomb. Both probes retain failed/inconclusive observations and cleanup disposition.
The host 2 GiB preflight applies; do not overlap these probes with other study runs.

Decision D, blocked learning/promotion and the single-physical-host limitation
remain regardless of either result. Image/runtime inspection alone never counts
as an enforcement observation. Final analysis must state which criteria actually
held and preserve negatives.
