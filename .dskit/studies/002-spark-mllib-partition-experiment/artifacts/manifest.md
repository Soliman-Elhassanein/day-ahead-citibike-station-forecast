# Artifact and Provenance Manifest — spark-mllib-partition-experiment

Register datasets, prepared snapshots, figures, tables, reports, and analytical
outputs with `dskit artifact PATH --kind KIND --source SOURCE --fingerprint VALUE`.
Do not place secrets or private/raw data in this manifest.

| ID | Kind | Path or URI | Fingerprint | Source | Created | Notes |
|---|---|---|---|---|---|---|
| ART-001 | dataset | data/interim/mllib_partition/subsample | sha256:c602bc74f85cb3c9cbdab95e7b1d1efd3be174dde66be946f1333c144d396de2 | Bernoulli sample (seed 42, fraction 0.037) of the pooled v006 train+validation splits (test never read); v006 tree sha256 9e843c21aa47d3db7c24415f9b2d5338cb312703bfa3a0b8f8056ac99fafb955 | 2026-12-16T11:01:55+00:00 | 2,000,404 rows of 54,113,133; zero nulls across 17 features and the departures target; reports/mllib_partition/subsample.json |
| ART-002 | report | reports/mllib_partition/subsample.json | sha256:feeca549b057fc1846e9ff57b0d940bd192ac98a3e7a8614919e90b9d26ffac1 | EXP-001 (citibike_spark.mllib_partition subsample) | 2026-12-16T11:01:55+00:00 | Subsample verification report: method, seed, counts, nulls, departures stats |
| ART-003 | dataset | data/interim/mllib_partition/split=train | sha256:4465b63892216662165ab5bd93e2ec6eea2be68d8024262217f431e989277a9f | Frozen training split of ART-001: label at train-p90 departures threshold 7.0, train-median NaN imputation; one-time randomSplit(seed 42, 0.8/0.2) | 2026-12-16T11:05:38+00:00 | 1,600,876 rows; 149,499 positives (9.34%); zero NaN/null after preparation |
| ART-004 | dataset | data/interim/mllib_partition/split=test | sha256:de5d811b087e56316cee39cd1f0a78d35aeaf1b94ade306d6a1415547ef35c31 | Frozen test split of ART-001: same label rule and train-fit imputation applied unchanged; membership never re-split | 2026-12-16T11:05:38+00:00 | 399,528 rows; 37,645 positives (9.42%); zero overlap with train keys |
| ART-005 | report | reports/mllib_partition/prepared_check.json | sha256:264e6204e8b8feed865b4db89d502df8d390ca5855600872c0e0a38f6f020279 | citibike_spark.mllib_partition check (stage 6 verification) | 2026-12-16T11:05:38+00:00 | Frozen-split verification: completeness, disjointness, class balance, NaN-free |
