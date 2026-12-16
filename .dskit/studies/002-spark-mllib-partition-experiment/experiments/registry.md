# Experiment Registry — spark-mllib-partition-experiment

Append every analytical attempt, including failed, abandoned, and unfavorable
ones. Create records with `dskit experiment "<title>"`.

| ID | Status | Hypothesis or question | Primary measure | Result | Record |
|---|---|---|---|---|---|
| EXP-001 | Completed | One-time seeded subsample from the prepared v006 station-hour data | Row count vs expected; nulls; departures stats | 2,000,404 of 54,113,133 rows (expected 2,002,186); zero nulls; departures mean 2.43 / sd 4.87 | [EXP-001.md](EXP-001.md) |

Allowed statuses: `Planned`, `Running`, `Completed`, `Failed`, `Abandoned`.
| EXP-002 | Completed | Partition-timing sweep for two Spark MLlib classifiers on the frozen splits | Median train/combined seconds + predictive stability across layouts | 30/30 cells; 1-partition clearly slowest (LR 5.61 s train vs ≤2.02 s), no consistent winner among 8/16/17, baseline fastest only via free prep; LR metrics identical across layouts, tree balanced accuracy 0.794–0.807 | [EXP-002.md](EXP-002.md) |
