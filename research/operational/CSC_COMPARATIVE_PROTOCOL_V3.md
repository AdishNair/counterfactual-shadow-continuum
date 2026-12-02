# CSC discriminating local comparative protocol v3

Status: fixed before evaluation collection, 2026-11-12. Question: do mirror-first
or whole-set admission improve timely complete requested-set evidence over FIFO
or ordinary nonpreemptive EDF, at matched resources, in two software domains?
This is a finite systems experiment, not physical cloud scaling or trust validation.

## Supersession and mechanism check

V2 (`7e7f562241b9900ebd08ae025793b1febd35198c4d9dc71b0268735e429f439f`)
was never collected. Its mirror-first branch submissions made mirror-first and
FIFO identical; common relative deadlines also made EDF equivalent. V2 and its
copied sources stay unchanged. No evaluation outcome was inspected to select v3.
V3 submits the exact same branch identities/actions/inputs with alternatives
before the mirror, representing a producer without embedded mirror preference.
One cell uses relative deadlines cycling 300/80/150 ms. Later epochs can then
overtake queued work by absolute deadline. FIFO/EDF preserve submission admission;
mirror-first prioritizes mirror admission; complete-set refuses an epoch's entire
speculative group when its full set does not fit available item capacity.
EDF is nonpreemptive, stable for equal deadlines, and does not change admission.
All policies share the same bounded executor, worker and ledger integrity checks.

`tests/test_scheduler_discrimination.py` must establish before collection:
canonical submissions do not distinguish FIFO/mirror-first; alternative-first
submissions admit different roles at capacity one; FIFO dispatches [long,urgent]
while EDF dispatches [urgent,long] behind an occupied worker. These fixtures test
decisions only; they are not experimental performance observations.

## Frozen design and budgets

Replication unit: workload seed. Six seeds 73411, 73427, 73439, 73453, 73471,
73483; no outcome-selected replacement. J1 traffic and cloud replica queueing
worlds run the same async coordinator, BranchManager, worker entrypoint,
PendingShadowLedger, OutcomeComparisonEngine and ActuatorGateway.
Four policies (FIFO, mirror-first, EDF, complete-set) cross six operating cells,
six seeds and two domains: 288 runs. Normal-cell production-only, one alternative
without mirror, and two alternatives without mirror add 36 runs. Total 324.
The JSON cell design is authoritative: normal; one-worker/three-item capacity;
120-ms overload; one-worker heterogeneous deadlines; K=1 at 20-ms pacing;
100-ms deadline at 120-ms assignment delay. K=2 otherwise, pacing 40 ms otherwise;
three workers except the named one-worker cells. Capacity is 3 or 12 items.
Each run: 30 epochs, horizon six ticks, first five excluded from performance
reductions. Run order shuffled once using 83119. All architecture comparisons
hold requested sets, input traces, relative deadlines, queue/byte limits, worker
counts and injected service delays fixed. Different K/mirror ablations are cost
diagnostics, not equal-request superiority tests. No predictor tuning occurs.

Primary outcome: timely complete requested-set fraction over the original 25
measured epochs; missing/dropped records stay in the denominator. H1 evidence
requires at least a 0.05 paired mean advantage with descriptive 95% whole-seed
bootstrap lower bound above zero in a declared matched cell. Report every cell;
no familywise discovery claim and no significance-based equivalence claim.
Six seeds provide limited precision, not a power guarantee for small effects.
Secondary: requested/admitted/completed K; timely evidence yield; complete sets
per production second and per provisioned worker-slot second including drain;
observed model CPU (startup/missing-result CPU unmeasured); production latency and
cadence; RSS/Python samples; item/byte high water; failures, loss and archive growth.
Resource metric definitions use the deterministic runner reduction. Native raw
resource/lifecycle/branch records are retained for the remaining secondary outcomes.
Actual offered assignments per production second are compared with workers divided
by injected assignment delay (an ideal capacity upper bound, not measured CPU).

H3 checks exact production/workload hash agreement within domain/seed across
matched modes, complete production coverage, source-aware replay, zero observed
unauthorized mutation and transfer of common modules. Code-line reuse is descriptive,
not an independent development-effort or architecture-novelty trial.

H2 uses only existing labeled post-hoc O5 diagnostics. V3's restored windows/replay
do not furnish independent held-out prospective reliability labels. No same-window
realized error becomes a pre-decision feature; no prospective trust claim is made.

## Integrity and safety

Freeze copied source/package/test closure, protocol SHA-256, config/cell order,
Python/platform identity before collection. Execute child runs from those copied
sources. Record each actual command, outcome, failure and partial artifact.
Do not overwrite outputs or retry a failed campaign under its identity. No failed
run is excluded/replaced. Analysis reports planned/completed/missing counts.
Changes to this protocol require an independent immutable successor before data.

Preflight and an independent parent monitor enforce at least 2 GiB available
Windows physical memory (GlobalMemoryStatusEx) and 2 GiB free disk. The monitor
samples every 250 ms, limits each child run to 120 s, and terminates only its owned
process tree on a breach. Each child has at most three warm workers, bounded
item/byte queues, finite transport deadlines and bounded cleanup. Preserve partial
output and exact stop reason. No unrelated process is killed. No cluster/service
startup, global configuration, public endpoint or paid resource is required.

Decision D and blocked learning/policy promotion remain. Cloud is a controlled
queueing test world with one-second completion resolution, completion-conditioned
latencies and explicit queue censoring, not Kubernetes scaling evidence. J1 is an
authored traffic model; independent SUMO findings keep their original source scope.
Prior-art differentiation and general operational value remain separate questions.
