<!-- History entry: 007; IBM step: 07; Created: 2026-12-16T11:15:00+00:00; Reason: Preparation complete with frozen splits (ART-003/004/005); planning the mllib modeling and timing experiment before running it. -->

# 07 — Modeling: spark-mllib-partition-experiment

Status: Complete

## Modeling Plan (declared before the sweep)

- Question: how do input-partition counts affect preparation, training, evaluation, and combined time — and do predictive metrics stay stable — for two RDD-based mllib classifiers on the frozen splits?
- **Baseline layout**: the unchanged input partitions of the persisted base RDDs (recorded at runtime, labeled separately from explicit repartition settings).
- **Layouts**: baseline, plus explicit repartitions of both training and test to {1, C, 2C, 2C+1} with C = 8 (`local[8]`): 1, 8, 16, 17.
- **Candidate models (fixed settings, chosen on training data only)**:
  - `lr`: `LogisticRegressionWithLBFGS.train(train, iterations=20, regParam=0.01, intercept=True)`. Prediction threshold: 0.5 by default; if the untimed warm-up shows training recall for class 1 below 0.05, the threshold is reset to the training-set predicted-probability quantile matching the training positive rate (prior matching, computed on training predictions only). The chosen threshold is frozen in `reports/mllib_partition/model_settings.json` before the timed sweep and never changed after.
  - `tree`: `DecisionTree.trainClassifier(train, numClasses=2, categoricalFeaturesInfo={0: 24, 1: 8, 2: 2, 3: 13}, impurity="gini", maxDepth=6, maxBins=32)`. Feature indices refer to the fixed FEATURES order (hour, day_of_week, is_weekend, month); maxBins ≥ every categorical arity. Correction before any timed run (the warm-up rejected {0:24, 1:7, 2:2, 3:12}): v006 encodes day_of_week 1–7 and month 1–12, and mllib categorical ranges are 0-based, so those two features declare one extra, unused bin each.
- **Fixed held-constant factors**: records and membership (frozen splits ART-003/004), feature vectors and encoding (17 features, train-fit medians), model settings, resources (`local[8]`, driver 16g, Spark 4.3.0 / Java 21 / Python 3.14), storage level `MEMORY_ONLY` for all cell-level caches, timing boundaries, and the same `countByValue()`-based metric computation.
- **Timed phases per repetition** (each ends after completed Spark actions):
  - preparation: build the cell's train/test RDDs (baseline: the persisted base RDDs; otherwise `repartition(P)`), persist, and materialize both with `count()`.
  - training: the mllib train call (LBFGS / tree induction), which completes real work.
  - evaluation: map `model.predict` over the test RDD and aggregate label/prediction pair counts.
  - combined = preparation + training + evaluation. Base-RDD construction happens once, untimed, before the sweep (assignment exclusion).
- **Repetitions**: one untimed warm-up run per model at the baseline layout (not recorded as a result); then 3 timed repetitions for every (model, layout) cell. Raw rows are appended incrementally so an interrupted run resumes without duplicating cells.
- **Measures**: preparation, training, evaluation, combined seconds (perf_counter); accuracy; recall class 0; recall class 1; balanced accuracy; actual train/test partition counts; event-log stage evidence (tasks, shuffle bytes, executor run time) per timed window via the existing `spark_bench.stage_metrics` parser.
- **Acceptance rules (predeclared)**:
  1. Runtime conclusions are drawn per model across layouts, using the 3-rep median and spread; a layout is "fastest" only if its median beats every other layout's median beyond their spreads' overlap.
  2. Predictive metrics are a guardrail, not a target: accuracy, balanced accuracy, and per-class recall must remain similar across layouts for the same model; a material change indicates an implementation fault to be investigated, not a partition effect.
  3. A careful experiment finding no speedup is a valid result.
- **Search budget**: none. No hyperparameter tuning during the sweep; settings are fixed before timed runs. The only pre-sweep adjustment is the predeclared LR-threshold rule.
- **Stopping rule**: if a cell fails, record the failure in the raw file and continue with the remaining cells; if total runtime exceeds the session budget, reduce to 2 reps per cell and record the deviation in EXP-002.

## Reproducibility Record

- Data: ART-003 (train, sha256:4465b638…) and ART-004 (test, sha256:de5d811b…).
- Seeds: split seed 42 (stage 6); threshold quantile sample seed 42; no other randomness (LBFGS and full-data tree induction are deterministic given data and settings).
- Environment: local[8], driver 16g, Spark 4.3.0, Java 21 (Temurin), Python 3.14.8, event log uncompressed under the Spark cache directory.
- Code: `citibike_spark.mllib_partition` (`warmup`, `sweep` subcommands); raw rows in `reports/mllib_partition/sweep_raw.jsonl`.

## Results

Recorded in EXP-002 and `08-evaluation.md` after the sweep; see those artifacts. No results were observed before this plan was fixed.
