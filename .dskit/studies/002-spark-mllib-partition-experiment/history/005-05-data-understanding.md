<!-- History entry: 005; IBM step: 05; Created: 2026-12-16T11:05:00+00:00; Reason: Collection complete (EXP-001 subsample verified); verifying subsample quality, class balance, and mllib API availability. -->

# 05 — Data Understanding: spark-mllib-partition-experiment

Status: Complete

## Structure and Distributions

- Unit: one station-hour row (station_id, forecast_date_ny, target_hour_ny); 2,000,404 rows; 17 candidate features + departures/arrivals counts + was_empty/was_full flags. *Measured (reports/mllib_partition/subsample.json, ART-001).*
- Feature ranges are valid and stable: hour 0–23, day_of_week 1–7, month 1–12, holiday/break distance features 0–362 days, four-week history means/variances 0+. *Measured (reports/mllib_partition/data_understanding.json).*
- Key integrity: 0 duplicate (station, date, hour) keys. *Measured.*
- Missingness: 0 nulls in any modeling column, but NaN is present by design in five columns — `days_until_next_summer_break` (20,906 rows, "no next summer break within the data horizon"), the four-week history means (13,417 rows each, "no four-week history") and variances (30,391 rows each). NaN is the v006 design's missing marker, distinct from null, and study 001 slices on these states (history_nan, var_nan groups). *Measured; interpretation from study 001 code and records.*
- Class-balance pre-check: whole-sample 90th-percentile departures threshold = 7.0; positives 187,144 (9.36%). The planned high-demand label is usable — imbalanced but not degenerate, and per-class recall plus balanced accuracy are required metrics anyway. *Measured.*

## Leakage Audit

- No feature engineering is added in this study; all 17 features are inherited from v006, which study 001 built under its midnight-as-of rule (a forecast uses only information available before its midnight forecast time). *Observed (study 001 records; project principles).*
- The label derives from the same row's `departures` count, the target of the same prediction task as study 001; no post-outcome variable is used as an input.
- The label threshold and all imputation values will be computed on training rows only, after the one-time split (assignment requirement). *Planned (stage 6).*
- The v006 `split=test` rows are never read; study 001's seal is preserved. *Observed (EXP-001).*
- Residual leakage caveat inherited from study 001: the public archive release times and the retrospective station crosswalk cannot establish a midnight-as-of evaluation for the original forecasting study (CHK-003 there). For this coursework, the timing question is out of scope: the assignment measures partition effects on runtime, not deployment validity. This limitation is stated in the notebook.

## Sampling Bias and Quality

- The subsample is Bernoulli per row with seed 42 over the pooled train+validation pool (EXP-001); v006 train shards are hash-shuffled, so the pool is uniformly mixed. Actual/expected row ratio −0.09%. *Measured.*
- Station-hour coverage inherits study 001's verified 2013–2020 coverage; no independent re-audit is performed here (out of scope for the assignment; study 001 EXP-001/EXP-005 remain the authority). *Assumed from prior evidence.*

## mllib Runtime Availability (recorded blocker, now lifted)

- The RDD-based `pyspark.mllib` API works under the pinned runtime (Spark 4.3.0, Java 21, Python 3.14): `LogisticRegressionWithLBFGS`, `LabeledPoint`, `Vectors` import and a toy training round-trips with correct predictions. *Measured (data_understanding.json, mllib_check).*

## Consequences for Preparation

- mllib LR and decision trees cannot consume NaN: the five NaN-bearing columns must be imputed, with values fit on training rows only and applied unchanged to test (stage 6). *Decided (assignment's fit-on-train rule).*
- Categorical treatment: hour, day_of_week, month are numeric-encoded; the tree gets a `categoricalFeaturesInfo` map for the genuinely categorical calendar features; LR consumes them as numeric, which is standard and recorded as a limitation. *Decided (stage 6).*

## Facts vs Assumptions

Measured: all counts, ranges, NaN counts, threshold pre-check, mllib availability. Assumed from prior evidence: v006 coverage and midnight-as-of construction. Decided: imputation policy, categorical map.
