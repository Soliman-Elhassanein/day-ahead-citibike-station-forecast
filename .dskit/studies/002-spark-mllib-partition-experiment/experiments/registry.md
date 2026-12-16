# Experiment Registry — spark-mllib-partition-experiment

Append every analytical attempt, including failed, abandoned, and unfavorable
ones. Create records with `dskit experiment "<title>"`.

| ID | Status | Hypothesis or question | Primary measure | Result | Record |
|---|---|---|---|---|---|
| EXP-001 | Completed | One-time seeded subsample from the prepared v006 station-hour data | Row count vs expected; nulls; departures stats | 2,000,404 of 54,113,133 rows (expected 2,002,186); zero nulls; departures mean 2.43 / sd 4.87 | [EXP-001.md](EXP-001.md) |

Allowed statuses: `Planned`, `Running`, `Completed`, `Failed`, `Abandoned`.
