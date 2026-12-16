<!-- History entry: 003; IBM step: 03; Created: 2026-12-16T10:42:43+00:00; Reason: Stages 1-2 complete; specifying data requirements for the partition experiment. -->

# 03 — Data Requirements: spark-mllib-partition-experiment

Status: Complete

## Required Data Concepts

| Concept | Definition | Granularity | Time requirement | Required quality |
|---|---|---|---|---|
| Station-hour observation | One prepared row per (station_id, forecast_date_ny, target_hour_ny) from the v006 export | Station-hour | 2013–2020 coverage as exported | No nulls in features or target (verified at stage 5) |
| Binary label | `high_demand`: 1 if `departures` exceeds the training-set 90th percentile of departures, else 0; threshold computed on training rows only | Station-hour | Same row | Fixed before any timed run; class balance reported per split |
| Feature vector (17 inputs) | `target_hour_ny`, `day_of_week`, `is_weekend`, `month`, 7 holiday/break distance features, `departures_mean_4w`, `departures_variance_4w`, `arrivals_mean_4w`, `arrivals_variance_4w` | Station-hour | Midnight-as-of (from study 001's leakage rule) | Identical encoding for both models; target excluded |
| Fixed train/test split | One seeded split of the subsample, created before any repartitioning, membership frozen | Row-level | Once | No records lost or duplicated across layouts (verified per layout) |
| Subsample | ~2M rows drawn once with a recorded seed and method from the v006 train+validation rows | Row-level | Once | Class distributions of subsample vs source reported |

## Population, Outcome, and Timing

- Target population: NYC Citi Bike station-hour observations as prepared in study 001 (65,600,025 station-hour keys; 63,787,869 rows with observed targets). *Observed (study 001 EXP-005/EXP-011).*
- Unit of observation: One station-hour row.
- Outcome/target definition: binary `high_demand` flag (owner decision, 2026-12-16); fallback labels if unusable: `was_empty`/`was_full` (present in v006) or net-flow imbalance.
- Observation window: 2013–2020 trip-derived history, as already prepared. No new data collection.
- Outcome window: Same-day hourly departures count, already materialized in v006 (`departures`).
- Availability cutoff: All features are midnight-as-of in v006 by study 001's construction; no feature engineering is added in this study, so no new leakage surface exists. Study 001's sealed test split is NOT used for scoring evidence; a fresh seeded split is drawn from the pooled train+validation rows of v006 (owner decision, 2026-12-16: the v006 test split stays sealed for study 001; the assignment's own split is independent coursework).

## Source Requirements

- Required sources: `data/processed/training_data/v006` (registered snapshot; 64 train shards, 16 validation shards as scaled in EXP-043; ART-fingerprinted in study 001). *Observed.*
- Required history and volume: pooled v006 `split=train` (44,618,527 rows) + `split=validation` (9,494,606 rows); subsample ~2M rows (~3.6%). *Observed (study 001 records).*
- Required identifiers and relationships: station_id, forecast_date_ny, target_hour_ny (identity columns only; not used as features).
- Acceptable formats and update frequency: Parquet, read once; no updates.
- Minimum completeness and accuracy: v006 verification passed in study 001 (row counts, split isolation, timing checks); stage 5 re-verifies the subsample only.

## Governance Requirements

- Ownership and access approval: Project owner (student); data already collected and fingerprinted under study 001 governance. Public Citi Bike data. *Project principles.*
- Permitted purpose: Coursework assignment `Spark_MLlib_Project_345882`; not operational use; not study-001 evidence.
- Sensitive attributes: None (public aggregate trip counts; no rider details). Raw data stays out of Git.
- Retention and minimization: Subsample only (~2M rows) for all timed work; full splits are only read to draw the subsample once.

## Gaps and Alternatives

- Missing requirements: None. All required columns exist in v006 (verified against the Parquet schema: 17 candidate features plus `departures`, `arrivals`, `was_empty`, `was_full`, and identity columns). *Observed (schema read, 2026-12-16).*
- Acceptable proxies and their limitations: The `high_demand` label is a proxy for operator-relevant demand spikes; its limitation (threshold sensitivity) is discussed in the notebook. `was_empty`/`was_full` are alternative event labels if class balance is unusable.
- Conditions that make the study infeasible: subsample class balance degenerate at the 90th percentile threshold (fallback labels available); mllib RDD classifiers unavailable in the pinned Spark 4.3.0 runtime (to be verified at stage 4/6 before the sweep).
