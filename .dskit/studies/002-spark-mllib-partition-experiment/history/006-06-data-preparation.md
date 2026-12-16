<!-- History entry: 006; IBM step: 06; Created: 2026-12-16T11:10:00+00:00; Reason: Data understanding complete: zero duplicates, usable 9.4% class balance at threshold 7, NaN pattern quantified, mllib API verified; preparing label, imputation, and the one-time split. -->

# 06 — Data Preparation: spark-mllib-partition-experiment

Status: Complete

## Selection and Exclusion

- Input: the one-time subsample (ART-001; 2,000,404 rows). No rows are excluded in preparation; all rows are used exactly once. *Observed (ART-003/ART-004 verification).*
- Excluded from the feature vector: identity columns (station_id, forecast_date_ny), the raw targets (departures, arrivals), and the was_empty/was_full flags (they are outcome-derived and would leak the label). *Decided.*

## Cleaning and Derivation

- **Label**: `label = 1.0` if `departures > 7.0` else `0.0`. Threshold 7.0 is the training rows' 90th percentile of departures, computed after the split so it never sees test rows. *Observed (reports/mllib_partition/prepared_split.json).*
- **NaN imputation**: the five NaN-bearing columns (`days_until_next_summer_break`, `departures_mean_4w`, `departures_variance_4w`, `arrivals_mean_4w`, `arrivals_variance_4w`) are imputed with the training rows' median of observed (non-NaN) values: 99.0, 0.75, 0.6667, 0.75, 0.6667. The same fitted values are applied unchanged to test rows (the assignment's fit-on-train rule). No missing indicators are added; the limitation is recorded for the notebook discussion. *Decided; values observed.*
- **Features**: the 17 v006 inputs, order fixed as listed in `citibike_spark.mllib_partition.FEATURES`; identical vectors for both classifiers. No scaling (LBFGS handles the ranges; the tree is scale-free) — recorded as a deliberate choice. *Decided.*
- **Categorical treatment for the tree**: `categoricalFeaturesInfo` will map hour (24 bins), day_of_week (7), month (12), is_weekend (2); all other features are treated as continuous by `DecisionTree.trainClassifier`. Chosen from training data only; no unseen-category handling is needed because the imputation covers all missing states. *Decided (modeling stage applies it).*

## Partitioning and Split Rule

- **One-time split**: `randomSplit([0.8, 0.2], seed=42)` on the subsample, executed once, before any repartitioning. Train 1,600,876 rows (149,499 positives, 9.34%); test 399,528 rows (37,645 positives, 9.42%). *Observed.*
- Split membership is frozen in the written Parquet (`data/interim/mllib_partition/split=train`, `split=test`); the sweep repartitions in-memory copies only and never re-splits. *Decided.*
- Verification (`citibike_spark.mllib_partition check`, ART-005): rows complete (train + test = 2,000,404), zero key overlap between splits, zero NaN/null in all features and the label after preparation. *Observed.*

## Data Version

- Prepared training split: tree SHA-256 `4465b63892216662165ab5bd93e2ec6eea2be68d8024262217f431e989277a9f` (ART-003).
- Prepared test split: tree SHA-256 `de5d811b087e56316cee39cd1f0a78d35aeaf1b94ade306d6a1415547ef35c31` (ART-004).
- These are the evaluation rows for the assignment's experiment. There is no separate sealed partition beyond this test split: the split itself is the assignment's evaluation partition, frozen and never used for any fitting (threshold, medians, model settings, layouts all derive from training data or fixed rules).

## Limitations

- The label threshold (90th percentile) is a proxy choice; class imbalance (~9.4% positives) means accuracy will be dominated by the negative class, which is why balanced accuracy and per-class recall are reported alongside (already required by the assignment).
- Median imputation blurs "no history" with "low history"; study 001 treated NaN as an informative state. This coursework accepts that simplification, recorded honestly in the notebook.
- The split is row-level random, not date-blocked: station-hours from the same date can appear in both splits. For this runtime-focused coursework that is acceptable (predictive metrics are a guardrail, not a deployment claim); stated as a limitation.

## Next

Modeling (stage 7): implement both mllib classifiers with fixed settings on these frozen splits and build the timing harness.
