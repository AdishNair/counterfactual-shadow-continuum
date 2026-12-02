# Supplementary material

## Table S1. Branch-event accounting

These counts describe evidence loss, not additional experimental replicates.
Each cell sums three runs after the configured warmup. K counts alternatives
and excludes the mirror; K=0 requests no shadow branches. Both mirrors and
alternatives contribute to the branch counts when requested.

- **Capacity drops:** unique branches marked dropped specifically because of
  scheduler capacity, distinct from executor item/byte rejection counters.
- **Failed completions:** unique branches assigned the ledger failure
  disposition; the label does not identify a failure's cause.
- **Observed post-deadline completions:** branches whose model-completion
  timestamp exceeds the production-commit journal's evidence deadline.
- **Completion time unavailable:** late receipts without a model-completion
  timestamp. These cannot be classified as actual post-deadline model completions.

A late receipt with a pre-deadline model timestamp is not counted as an actual
post-deadline completion. Categories are not a partition of requested work.
Counts use unique epoch/branch pairs within each run, followed by cell sums;
production branches are excluded. The continuous condition has no executed
run and is not treated as a zero-count observation.

| K | Condition | Capacity drops | Failed completions | Observed post-deadline completions | Completion time unavailable |
|---:|---|---:|---:|---:|---:|
| 0 | CPU | 0 | 0 | 0 | 0 |
| 0 | Memory | 0 | 0 | 0 | 0 |
| 0 | Normal | 0 | 0 | 0 | 0 |
| 0 | Storage | 0 | 0 | 0 | 0 |
| 1 | One slot | 1402 | 0 | 0 | 0 |
| 1 | CPU | 0 | 13 | 0 | 0 |
| 1 | 120-ms delay | 1095 | 48 | 1215 | 20 |
| 1 | 400-ms delay | 1485 | 0 | 388 | 8 |
| 1 | Memory | 0 | 5 | 1 | 0 |
| 1 | Normal | 292 | 13 | 139 | 31 |
| 1 | Storage | 0 | 24 | 0 | 0 |
| 2 | One slot | 2747 | 0 | 0 | 0 |
| 2 | CPU | 31 | 89 | 0 | 0 |
| 2 | 120-ms delay | 2385 | 60 | 1203 | 15 |
| 2 | 400-ms delay | 2713 | 0 | 387 | 6 |
| 2 | Memory | 28 | 93 | 1 | 1 |
| 2 | Normal | 10 | 93 | 0 | 0 |
| 2 | Storage | 61 | 142 | 1 | 6 |
| 2 | Store: control | 510 | 33 | 101 | 43 |
| 2 | Store: preappend | 434 | 48 | 45 | 82 |
| 2 | Store: sustained | 452 | 40 | 89 | 42 |
| 2 | Store: temporary | 427 | 54 | 72 | 29 |
| 2 | Store: torn | 636 | 83 | 114 | 62 |
