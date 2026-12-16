<!-- History entry: 002; IBM step: 02; Created: 2026-12-16T10:42:19+00:00; Reason: Business understanding recorded from the assignment PDF and owner decisions; translating into the analytic approach for the partition experiment. -->

# 02 — Analytic Approach: spark-mllib-partition-experiment

Status: Complete

## Question Translation

- Business question: Deliver the course assignment: how do input partition counts affect measured runtime and predictive performance for two Spark MLlib classifiers?
- Analytic question: Quantify the effect of the input-partition count P ∈ {baseline, 1, C, 2C, 2C+1} (C = 8, local[8]) on preparation time, training time, evaluation time, combined measured time, accuracy, balanced accuracy, and per-class recall, for two RDD-based mllib classifiers on a fixed binary classification dataset, holding records, membership, features, model settings, and resources constant. *From stakeholder (assignment).*
- Unit of analysis: One timed repetition of one (model, layout) cell; predictions are made per station-hour row (binary label).
- Required output: Raw results table (one row per model × layout × repetition with actual partition counts and all timings/metrics), three required plots, Spark execution evidence, conclusions and limitations, in one reproducible notebook plus a 15-minute presentation. *From stakeholder (assignment).*

## Approach

- Approach type: Experimental (controlled measurement study) with predictive components (two binary classifiers are trained and scored per cell). The estimand is runtime behavior, not deployment of a predictive model.
- Why this approach fits the decision: The assignment prescribes a controlled experiment: fixed everything, vary only partition layout, repeat measurements, use Spark evidence to explain patterns. *From stakeholder (assignment).*
- Candidate method families: RDD-based `pyspark.mllib` binary classifiers only (assignment scope). Owner decision (2026-12-16): `LogisticRegressionWithLBFGS` (linear, settings: iterations, regParam, threshold recorded) and `DecisionTree.trainClassifier` (non-linear, settings: maxDepth, maxBins, categoricalFeaturesInfo recorded).
- Why a simpler approach is or is not sufficient: A single-run, single-layout measurement would not support the assignment's consistency-across-repetitions question or distinguish partition effects from run-to-run noise; repeated timed runs after an untimed warm-up are required. *From stakeholder (assignment).*

## Evidence Design

- Comparison or baseline: The unchanged input-partition baseline, labeled separately from explicit repartition settings even when counts coincide. *From stakeholder (assignment).*
- Primary measure: Combined measured time (preparation + training + evaluation, in seconds) per (model, layout); the assignment's headline comparison is training time and combined time versus partition count. Preparation here means per-layout transformation work on already-prepared base RDDs (repartitioning and any cell-level mapping), not the one-time base-RDD construction, which the assignment excludes from the measured time. *From stakeholder (assignment).*
- Guardrail measures: Accuracy, balanced accuracy, recall for class 0 and class 1 per (model, layout); train/test row counts and class counts verified identical across layouts (no records lost or duplicated); actual partition counts recorded. *From stakeholder (assignment).*
- Uncertainty method: Variability across timed repetitions per cell (report per-cell spread, visible in the required plots); untimed warm-up per model before timed runs. *From stakeholder (assignment).*
- Validation strategy: One fixed seeded train/test split created before any repartitioning and reused for every cell; class distributions and counts reported for both splits; preprocessing (label threshold, feature mapping) computed on training rows only. *From stakeholder (assignment).*
- Predeclared subgroups or slices: Per-class recall (class 0 and class 1) across layouts — the assignment's predictive-stability check. No other slices. *From stakeholder (assignment).*

## Assumptions and Identifiability

- Assumptions required for the claim: (1) resources, data content, membership, and model settings are genuinely constant across cells; (2) each timed phase ends after the relevant training call or action finishes (lazy execution handled); (3) caching/persistence prevents recomputation from contaminating timings; (4) a partition-layout change alters task division but not CPU count. *From stakeholder (assignment).*
- Association or causal interpretation: With all else held fixed and layouts varied one at a time, observed timing differences are attributable to the partition layout (a causal claim within the experiment's local-mode context). Generalization beyond local[8] and this dataset is out of scope and must be stated as a limitation.
- Conditions that would falsify the approach: Changing any held-constant factor mid-experiment; re-splitting after repartitioning; timing lazy transformations without completing actions; including one-time base-RDD preparation in measured time; per-class recall or accuracy changing materially across layouts (would indicate a bug, since layouts must not change records or membership).

## Decision Gate

- Minimum evidence to continue: Prepared base RDDs persisted with verified fixed membership and counts; both classifiers trainable and scorable end to end through Spark on the local[8] runtime; timing boundaries verified (a timed run completes real work).
- Blocking unknowns: None known. The label threshold and classifier settings must be fixed on training data before the timed sweep begins.
