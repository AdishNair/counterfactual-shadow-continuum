# CSC matched local architecture protocol v1

Status: preregistration; freeze with `experiments.architecture_study freeze` before
collection. This study is a finite local software experiment, not cloud deployment
or SUMO validation. Historical O5 supplies independent simulator evidence separately.

Question: does fixed mirror-first admission improve timely complete requested-set
evidence over conventional bounded FIFO? Does whole-set capacity admission help?
H1 is supported in this cohort only if the paired seed mean completeness advantage
is at least 0.05 and its descriptive 95% seed-bootstrap lower bound is positive.
This does not establish novelty; ordinary FIFO/group admission are known mechanisms.
H3 requires matched production/workload trajectory identities, zero observed
unauthorized mutations, valid replay and explicit requested/admitted/completed
accounting in both state/action/metric contracts. These tests cannot establish
hostile containment, adapter development cost advantage, or universal generality.

## Design fixed before data

Six independent workload seeds: 73411, 73427, 73439, 73453, 73471, 73483. Seed is the
replication unit. Traffic J1 and cloud-replicas-v1 use the same async coordinator,
warm processes, gateway, ledger, result validation and append-only evidence store.
Each run has 30 epochs, first five excluded from performance reductions. No failed
run is excluded or replaced. Run order is shuffled once with RNG seed 83119.
This small finite design estimates operating regions; it has no claimed power for
small effects or equivalence. Six clusters give fragile intervals. All conditions,
including negatives, must be reported. No tuning after evaluation begins.

Primary metric: complete requested-set fraction (original requested mirror and K,
not the admitted subset) over post-warmup epochs. Production-only is not complete
decision evidence. Secondary: completed K/requested K, valid timely alternatives,
complete sets per measured production second, complete sets per provisioned
worker-slot second (including post-production drain), instrumented worker model CPU, production cadence/path tails,
RSS/Python trends, executor item/byte high water, worker failures, evidence loss,
immutable archive growth and exact replay. Worker startup CPU is unmeasured;
slot-seconds and model CPU must not be described as total CPU or monetary cost.
Missing durable comparison records count as lost evidence in the original epoch
and requested-K denominators. Model CPU is reported only for results carrying that
measurement; absence is not zero work. Provisioned slot time excludes warmup and
startup, includes drain, and is separate from production observation time.
Latency/throughput/SLA/resource metrics in cloud are queueing-test-world units;
one-second completion resolution and censored unfinished requests remain explicit.
Cloud inputs are realized workload replay, not an arrival forecast. No future
realized error is exposed to a pre-decision reliability rule.

Main sweep: each seed/domain runs the eight predeclared cells in the frozen JSON
with mirror-first, FIFO, and complete-set capacity admission. They vary workers
(1,3), K (1,2), pacing (20,40 ms), injected assignment delay (0,30,40,120 ms),
deadline (100,300 ms), and physical task capacity (3,12). This is a targeted
operating-region design, not an exhaustive factorial or interaction estimate.
Equal cells hold all budgets, requested actions and inputs fixed across strategies.

FIFO admits in submitted order. Mirror-first sorts only within an epoch. Current
plans already submit mirror then alternatives; thus these two strategies have the
same ordering in this design. Nonpreemptive EDF with a common relative deadline
also orders monotonic epoch arrivals identically to FIFO. Do not claim a novel
EDF implementation or fabricate an EDF speedup. Its equivalence is analytical,
not an extra independent execution. Whole-set capacity admission rejects an
entire epoch's speculative group if available physical/task capacity is too small;
all original requests stay in completeness denominators. It makes no latency
prediction and is an ordinary group-admission comparator, not a new algorithm.

At the normal cell add production-only, single alternative without mirror, and
two alternatives without mirror. CSC K=2+mirror is already present in the main
sweep. Different K/mirror modes are diagnostic cost ablations; their evidence
fractions are not a fair same-request-set superiority test. Total 324 finite runs.
Analysis reports paired seed differences and intervals across cells without
epoch-level pseudo-replication. No multiplicity-adjusted discovery claim.

## Integrity, failures and resource envelope

Freeze all runtime Python sources, runner, replay, analysis, protocol and targeted
tests with SHA-256 plus copied bytes. Check source before each run and after
collection. Retain the original immutable O5 archive. Each campaign and run uses
a new output directory; records are never overwritten. Data/analysis hashes and
failure dispositions are sealed. No retries, replacements or post hoc exclusions.

Preflight each run: at least 2 GiB available host memory and 2 GiB free disk;
at most three warm children, bounded task/byte queues and existing worker timeouts.
If unavailable, seal the campaign BLOCKED with completed/partial/remaining cells;
do not lower the margin or kill unrelated processes. Each run takes roughly
1.2 seconds of paced production plus bounded startup/drain; the campaign is finite.
No paid resources, cluster mutations or public services. Cgroup tests, independent
hosts and a 10,000-epoch study are separately governed and not implied by this gate.

## Reliability and interpretation

Historical mirror analysis is post hoc and separately archived. O5 windows are
independent restored windows without justified chronological history. Same-window
mirror error cannot be used for prospective gating. A confirmatory prospective
trust claim requires a separate data-timing protocol and held-out collection;
this protocol grants no Decision D or learning/promotion change.

GO still requires distinctive prior-art differentiation and meaningful fair
comparative value. Local transfer alone supports neither GO nor STOP. If resource
blocks prevent necessary studies, the primary verdict must be INCONCLUSIVE with
the exact unfinished gates; do not rename incomplete work a successful campaign.
