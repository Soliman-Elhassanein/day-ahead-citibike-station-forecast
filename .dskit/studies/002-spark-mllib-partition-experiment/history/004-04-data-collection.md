<!-- History entry: 004; IBM step: 04; Created: 2026-12-16T10:43:00+00:00; Reason: Data requirements being specified directly against the already-prepared station-hour dataset; collection is a one-time seeded subsample from the registered v005/v006 snapshot. -->

# 04 — Data Collection: spark-mllib-partition-experiment

Status: Complete

## Sources

| Source | Owner | Collected by | Snapshot identifier |
|---|---|---|---|
| `data/processed/training_data/v006` (pooled split=train + split=validation) | Project owner (prepared in study 001, from public Citi Bike trip data and station status archives) | `PYTHONPATH=src .venv/bin/python -m citibike_spark.mllib_partition subsample` | v006 Parquet tree SHA-256 `9e843c21aa47d3db7c24415f9b2d5338cb312703bfa3a0b8f8056ac99fafb955` (study 001 ART-050 lineage); subsample output fingerprint recorded in this study's artifact manifest |

## Collection Method and Lineage

- No new external data was collected. The only collection act is a one-time subsample drawn from the already-prepared and fingerprinted v006 snapshot of study 001. *Observed.*
- Method: Spark DataFrame Bernoulli sampling, `fraction=0.037`, `seed=42`, applied to the pooled v006 train and validation splits. Study 001's v006 `split=test` is never read, preserving that study's sealed-test discipline. The subsample keeps identity columns (station_id, forecast_date_ny, target_hour_ny), all 17 candidate features, the count targets, and the `was_empty`/`was_full` event flags. *Observed (src/citibike_spark/mllib_partition.py, EXP-001).*
- Output: `data/interim/mllib_partition/subsample` (Parquet); report `reports/mllib_partition/subsample.json` (row counts, per-column null counts, departures statistics).

## Sampling and Coverage

- Source pool: 54,113,133 rows (44,618,527 train + 9,494,606 validation). Subsample expected ~2.0M rows. *Observed (study 001 records; subsample report).*
- Time coverage: 2013–2020, inherited from v006 unchanged.
- Coverage against requirements: every column required by stage 3 is present in the v006 schema (verified against the Parquet schema). *Observed.*

## Failures, Exclusions, and Quality

- Excluded: v006 `split=test` (study 001 seal), rider-level data (never existed in v006), identity columns from modeling use.
- Quality checks at collection: actual vs expected subsample row count; per-column null counts over all 17 features and the departures target; departures mean/sd recorded as the class-balance proxy. Failures: none recorded at time of writing (report JSON is the durable record).
- The subsample is written once (`mode=error`); a rerun refuses to overwrite, enforcing the assignment's subsample-once rule in code.

## Permissions and Governance

- Public Citi Bike data, coursework purpose, governed by project principles. Raw data out of Git; only small aggregate reports and code are committed. *Project principles.*

## Sufficiency Decision

- The subsample is sufficient to continue: it covers the required features, target, and volume for the partition experiment, with no new data requirements outstanding. Decision recorded after verification checks pass in EXP-001. *Observed.*
