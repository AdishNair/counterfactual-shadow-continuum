# Cycle 6 Gate A final analysis

**Status:** Deterministically regenerated from immutable evidence, 2026-10-07.
All statistics are descriptive (three paired factorial run units), not hard-real-time.

## Accounting and continuous condition

| Scheduled | Attempted | Executed | Pre-flight blocked | Completed / anomalous |
|---:|---:|---:|---:|---:|
| 70 | 70 | 69 | 1 | 69 / 0 |

The 54 factorial and 15 storage-fault runs completed. The 10,000-epoch condition
is **NOT TESTED**: 1,812,451,328 available-memory bytes failed the frozen 2 GiB
start gate before any production epoch. No continuous OLS/Theil-Sen test ran.
**CONTINUOUS MEMORY STUDY: NOT TESTED. LONG-RUN MEMORY PLATEAU: NOT ESTABLISHED.
INDEFINITE BOUNDED MEMORY: NOT ESTABLISHED.**

## Warm K=2 cadence and yield

The per-run deterministic JSON/CSV supplies every condition's p50/p90/p95/p99,
maximum, >44-ms count, and defined decision latency. This key contrast table uses
cell medians except worst individual maximum; >44-ms is all three runs/1,350.

| Condition | p50/p90/p95/p99/max ms | >44 ms | Complete | Mirror | Admitted K | Completed K |
|---|---|---:|---:|---:|---:|---:|
| normal | 40.354/41.318/42.180/43.240/48.394 | 10 (0.74%) | 96.22% | 97.33% | 99.74% | 97.44% |
| CPU | 40.474/42.159/42.741/43.833/52.627 | 13 (0.96%) | 95.78% | 97.56% | 98.93% | 96.78% |
| memory | 40.381/41.794/42.533/43.180/53.197 | 7 (0.52%) | 96.00% | 97.56% | 99.15% | 96.70% |
| storage | 40.422/42.392/42.730/43.793/**61.757** | 11 (0.81%) | 93.11% | 95.56% | 98.11% | 94.48% |
| 120 ms delay | 40.337/40.615/41.036/42.838/49.037 | 10 (0.74%) | 0.22% | 0.44% | 30.30% | 0.22% |
| 400 ms delay | 40.336/40.563/40.620/42.464/50.167 | 2 (0.15%) | 0% | 0% | 30.52% | 0% |
| one slot | 40.318/40.536/40.582/40.656/47.311 | 1 (0.07%) | 0% | 96.44% | 0% | 0% |

Normal and bounded CPU/memory/storage yield are supported short-run findings;
delays do not sustain complete evidence. One slot supports mirror-first reduction
only in that tested condition. The 61.757-ms maximum prevents a uniform/robust
cadence claim.

## Executor and optional storage

Configured executor limits were 12 tasks and 16,777,216 serialized request
bytes. High-water was 12 tasks and 43,268 payload bytes; item/byte rejections
were zero. Serialized bytes are not interpreter/process memory.

Every control, preappend, temporary, sustained, and torn-write/recovery fault run
preserved 200 production epochs. Control/preappend/temporary/torn had 100%
persisted CFR; sustained unavailability reached the 256-item spool and durable
complete evidence fell to 0% while production continued. This separates
production survival, generated/spooled/dropped evidence, and durable persistence.
It supports logical optional-evidence isolation for this fault model—not
whole-disk tolerance, exactly-once persistence, or production readiness. Unlike
Cycle 5's transient CFR append abort, the tested Cycle 6 optional-store faults
did not abort production.
