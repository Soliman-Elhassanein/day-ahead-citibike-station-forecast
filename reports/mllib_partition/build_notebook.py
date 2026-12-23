"""Build the course-assignment notebook for the Spark MLlib partition experiment.

Creates notebooks/spark_mllib_partition.ipynb in the assignment's required
section order. The notebook is executed separately (nbconvert --execute).
"""

import sys

import nbformat as nbf

sys.path.insert(0, "src")

nb = nbf.v4.new_notebook()
cells = []
md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

# ---------------------------------------------------------------- 1. Question
cells.append(
    md(
        """# Spark MLlib partition experiment

**Course project assignment — investigating how the number of input data
partitions affects preparation time, training time, evaluation time, and
predictive performance for two Spark MLlib classifiers.**

## 1. Project question, dataset description, source link, and label definitions

**Question.** How does the input-partition count affect (a) preparation time,
(b) training time, (c) evaluation time, (d) combined measured time, and (e)
predictive performance (accuracy, balanced accuracy, recall per class) for two
RDD-based `pyspark.mllib` classifiers — and what Spark execution evidence
explains the observed patterns?

**Dataset.** We use the station-hour dataset already prepared for our project:
one row per (Citi Bike station, forecast date, target hour), built from the
public Citi Bike trip data and station-status archives
(https://citibikenyc.com/system-data, station snapshots via
https://www.kaggle.com/datasets/rosenthal/citi-bike-stations and The Open Bus).
From a pool of 54,113,133 prepared rows we drew a one-time Bernoulli subsample
(`DataFrame.sample`, fraction 0.037, seed 42): **2,000,404 rows**.

**Label definition (binary).** `high_demand = 1` if the station-hour's
`departures` count exceeds **7** — the 90th percentile of departures computed on
**training rows only** — else `0`. The task: predict whether a station-hour
will see unusually high demand, one day ahead.

**Features (17).** Target hour, day of week, weekend flag, month, nine
holiday/break distance features, and four four-week history statistics
(departures/arrivals mean and variance). Both classifiers receive exactly the
same records, feature vectors, label encoding, and train/test membership.

**Feature types.** Four calendar codes (hour 0–23, day of week 1–7, weekend
0/1, month 1–12), nine day-count distances to holidays and school breaks, and
four numeric history statistics. The final feature vector has length 17."""
    )
)

# ------------------------------------------------------- 2. Environment/setup
cells.append(
    md(
        """## 2. Environment and experimental setup

All experiments run on a fixed local Spark session: master `local[8]` (C = 8
cores for Spark tasks), driver memory 16g, held constant for the entire
experiment. One untimed warm-up per model, then **3 timed repetitions** for
every (model, layout) cell.

**Parallelism layouts** (both train and test repartitioned):
- `baseline` — the unchanged input partitions of the prepared Parquet splits
  (labeled separately even though it is not an explicit repartition);
- explicit repartitions to **1, C = 8, 2C = 16, 2C + 1 = 17** partitions.

Everything else is held constant: records, train/test membership,
preprocessing, model settings, resources, storage levels
(`MEMORY_ONLY`), and timing boundaries."""
    )
)

cells.append(
    code(
        """import sys
from pathlib import Path

# Work from the project root regardless of where the notebook is launched.
root = Path.cwd()
if not (root / "src" / "citibike_spark").exists():
    root = root.parent
print("project root:", root)

import os

os.chdir(root)
sys.path.insert(0, str(root / "src"))

import matplotlib.pyplot as plt
import pandas as pd
from IPython.display import Image, display

import citibike_spark.mllib_partition as mp

spark = mp.sweep_session()  # local[8], driver 16g, event log enabled
print(spark.sparkContext.master, "| Spark", spark.version)
print("C =", mp.THREADS, "cores | driver memory", mp.DRIVER_MEMORY)
print("layouts:", mp.LAYOUTS, "| reps:", mp.REPS)"""
    )
)

# ------------------------------------------------ 3. Data exploration / prep
cells.append(
    md(
        """## 3. Data exploration and preprocessing

The subsample is clean: **zero duplicate (station, date, hour) keys**, zero
nulls in any modeling column. Five columns carry a `NaN` missing marker by
design (`days_until_next_summer_break`: no summer break within the data
horizon; the four-week history statistics: no history window yet). Since
mllib's LBFGS and decision trees cannot consume `NaN`, those values are
**imputed with the training rows' median of observed values** — the same
fitted values are applied unchanged to the test rows (fit-on-train rule).

**Fixed split.** One `randomSplit([0.8, 0.2], seed=42)` **before any
repartitioning**; membership is frozen in the written Parquet and never
re-split (repeating `randomSplit` after repartitioning can change membership
even with the same seed)."""
    )
)

cells.append(
    code(
        """import json

with open("reports/mllib_partition/data_understanding.json") as handle:
    understanding = json.load(handle)
print("rows:", understanding["rows"], "| duplicate keys:", understanding["duplicate_keys"])
print("NaN counts (only columns with NaN):")
display({k: v for k, v in understanding["nan_counts"].items() if v})
print("mllib API check:", understanding["mllib_check"])

with open("reports/mllib_partition/prepared_split.json") as handle:
    split_report = json.load(handle)
print("label threshold:", split_report["threshold"], "(train-set 90th percentile of departures)")
print("imputation medians:", split_report["nan_imputation"]["medians"])
balance = pd.DataFrame(split_report["class_balance"]).T
balance["rows"] = balance.sum(axis=1)
for label in ("0", "1"):
    balance[f"class {label} %"] = (100 * balance[label] / balance["rows"]).round(2)
display(balance.rename(columns={"0": "class 0", "1": "class 1"}))"""
    )
)

cells.append(
    code(
        """import json

with open("reports/mllib_partition/prepared_check.json") as handle:
    check = json.load(handle)
print("rows complete:", check["rows_complete"], "| split overlap:", check["key_overlap_between_splits"])
print("NaN after preparation:", check["nan_or_null_features_after_preparation"])

# The prepared base RDDs: built once, persisted, unchanged during the experiment.
base = mp.base_rdds(spark)
for name, rdd in base.items():
    print(f"{name}_base: {rdd.count():,} rows, {rdd.getNumPartitions()} partitions (this is the baseline layout)")"""
    )
)

# ---------------------------------------------------- 4. Models and timings
cells.append(
    md(
        """## 4. Two classifiers, the repeated timing experiment, and Spark evidence

**Why these two.** Both learn a binary label from dense numeric features
through the RDD API, and they work differently. Logistic regression is a linear
model fitted by 20 rounds of gradient steps over all the data. A decision tree
is a non-linear model that gathers split statistics level by level and can use
the calendar codes as categories. So partitioning is tested on two different
communication patterns.

**Encoding and unseen categories.** Both models get the same 17 numbers, with
no scaling. Logistic regression reads the calendar codes as ordered numbers,
which limits what it can learn from them. The tree treats them as categories,
with one slot for every possible calendar value, so a value missing from
training cannot fall outside the encoding.

**Models (fixed settings, chosen on training data only).**
- **Logistic regression** — `LogisticRegressionWithLBFGS`, 20 iterations,
  regParam 0.01, intercept, threshold 0.5 (kept after the warm-up: training
  recall for class 1 was 0.52, so no threshold adjustment was needed).
- **Decision tree** — `DecisionTree.trainClassifier`, gini, maxDepth 6,
  maxBins 32, `categoricalFeaturesInfo` for hour (24), day-of-week (8 bins for
  the 1–7 encoding), weekend (2), month (13 bins for the 1–12 encoding).

**Timing boundaries (lazy execution handled).** Each timed phase ends **after
completed Spark actions**:
- *preparation*: build the cell's train/test RDDs (`repartition(P)`, persisted,
  materialized by `count()`) — the baseline uses the persisted base RDDs as-is;
- *training*: the mllib train call itself;
- *evaluation*: `predict` over the test RDD plus a `countByValue()` metric
  aggregation.

Base-RDD construction happens once, untimed, outside the benchmark, so it is
excluded from the combined measured time. An untimed warm-up runs per model
before the timed repetitions."""
    )
)

cells.append(
    code(
        """with open("reports/mllib_partition/model_settings.json") as handle:
    display(json.load(handle))"""
    )
)

cells.append(
    code(
        """# Run the sweep (idempotent: cells already recorded in the raw file are skipped).
# Full run: 2 models x 5 layouts x 3 timed repetitions, after one untimed warm-up per model.
mp.warmup()
mp.sweep()"""
    )
)

cells.append(
    code(
        """# The raw results table: one row per model, layout, and repetition.
raw = pd.DataFrame([__import__("json").loads(line) for line in open("reports/mllib_partition/sweep_raw.jsonl")])
raw["accuracy"] = raw["metrics"].map(lambda m: m["accuracy"])
raw["recall_0"] = raw["metrics"].map(lambda m: m["recall_0"])
raw["recall_1"] = raw["metrics"].map(lambda m: m["recall_1"])
raw["balanced_accuracy"] = raw["metrics"].map(lambda m: m["balanced_accuracy"])
columns = [
    "model", "layout", "rep", "train_partitions", "test_partitions",
    "prep_s", "train_s", "eval_s", "combined_s",
    "accuracy", "recall_0", "recall_1", "balanced_accuracy",
]
display(raw[columns].style.format({"accuracy": "{:.4f}", "recall_0": "{:.4f}", "recall_1": "{:.4f}", "balanced_accuracy": "{:.4f}"}))"""
    )
)

cells.append(
    code(
        """# Same records in every layout: each run counted the same train and test rows.
print(raw[["train_rows", "test_rows"]].drop_duplicates().to_string(index=False))

# Summarized results: per-cell medians over the 3 repetitions.
mp.summarize()
with open("reports/mllib_partition/sweep_summary.json") as handle:
    summary = pd.DataFrame(json.load(handle)["cells"])
display(
    summary[["model", "layout", "train_partitions", "test_partitions", "prep_s", "train_s", "eval_s", "combined_s", "accuracy", "balanced_accuracy", "recall_0", "recall_1"]]
    .assign(
        **{
            key: summary[key].map(lambda s: round(s["median"], 4))
            for key in ["prep_s", "train_s", "eval_s", "combined_s", "accuracy", "balanced_accuracy", "recall_0", "recall_1"]
        }
    )
)"""
    )
)

cells.append(
    code(
        """# Required plots (rendered from the raw results; variability visible).
for name in ("train_time", "combined_time", "predictive_performance"):
    display(Image(filename=f"reports/mllib_partition/figures/{name}.png"))"""
    )
)

cells.append(
    md(
        """**Supporting Spark evidence** (from the session event log, per timed window):

- At **1 partition**, logistic-regression training runs **25 tasks** versus
  **232** at the baseline. With one partition only one core can work on the
  data, so training is 2.8x (LR) and 3.5x (tree) slower than at 8 partitions.
- Every explicit layout moves about **206.5 MB** of shuffle (read plus write,
  train and test) in the preparation phase. The baseline moves almost none.
- At 16–17 partitions the task count roughly doubles (LR: 255 -> 485)
  without any time benefit: per-task work is already large enough at this data
  size, so the extra tasks only add overhead. No stage spilled to disk in any
  measured window."""
    )
)

# ------------------------------------------------------------- 5. Discussion
cells.append(
    md(
        """## 5. Discussion of findings and limitations

### Findings

1. **One partition is clearly the worst.** Median training time is 5.61 s (LR)
   and 4.24 s (tree), against 2.02 s and 1.21 s at 8 partitions. Preparation
   and evaluation are also slowest there. The event log shows the cause: one
   partition means one task at a time on the data.
2. **Little gain above 8 partitions.** Training medians at 8, 16 and 17 differ
   by about 0.1 s or less (LR 2.02 / 1.93 / 1.93 s, tree 1.21 / 1.13 / 1.11 s).
   The small drop does not repay the extra preparation or evaluation work in
   combined time.
3. **The unchanged baseline is fastest for both models.** Median combined time
   is 2.28 s (LR) and 1.71 s (tree), against at least 2.91 s and 2.87 s for any
   explicit layout. It skips the repartition shuffle, and it also **trains**
   faster (LR 1.56 s, tree 0.63 s). A likely reason, not tested here: PySpark's
   `repartition` rewrites the records in batches of 10, which makes them costlier
   to read back. The tree result holds in all three runs. The LR result is less
   firm: its first baseline run took 3.51 s, slower than some explicit layouts.
4. **Predictive performance is stable across layouts.** Logistic regression
   produces bit-identical metrics in every layout (same records + same LBFGS
   = same model). The decision tree moves slightly (balanced accuracy
   0.794–0.807) because mllib's tree binning aggregates per-partition feature
   summaries, so repartitioning can shift bin boundaries. The tree beats LR on
   balanced accuracy (0.80 vs 0.75) and recall for the positive class — a
   model observation, not a layout effect.

### Effect on each phase

- **Preparation:** near zero for the baseline (cached data is only counted);
  about 1–2.8 s for explicit layouts, worst at one partition.
- **Training:** worst at one partition, best at the baseline, flat from 8 to 17.
- **Evaluation:** worst at one partition (about 0.7–0.9 s). For explicit
  layouts of 8 or more the medians are about 0.1–0.4 s. The baseline
  (about 0.5–0.6 s) is slower than these.

### Limitations

- Results are for `local[8]`, ~2M rows, 17 dense features, and these two
  mllib learners; no claim is made for clusters, other data sizes, or other
  model families.
- The label is a 90th-percentile proxy (~9.4% positives); accuracy alone
  would flatter both models, so balanced accuracy and per-class recall are
  reported throughout.
- Median imputation blends "no history" with "low history", and the split is
  row-level random rather than date-blocked — acceptable for a runtime study,
  noted for completeness.
- Native BLAS is unavailable in this environment (JVM fallback used),
  constant across all cells, so comparisons remain fair.

### Conclusion

Input partitions change **how work is divided, not how much work exists**. One
partition leaves cores idle and is clearly slowest. Going past the 8 cores adds
tasks but no useful speedup. At this size the unchanged layout is the best
choice: repartitioning costs a shuffle and did not pay it back.

### References

- Course project brief. *Spark MLlib partition experiment* (provided assignment PDF, `Spark_MLlib_Project.pdf`).
- Citi Bike. *System Data* (trip archives). https://citibikenyc.com/system-data
- Citi Bike trip archive index (source used by the project downloader). https://s3.amazonaws.com/tripdata/index.html
- Rosenthal, E. *Citi Bike Stations* (historical station-status archives, Kaggle; CC BY 4.0). https://www.kaggle.com/datasets/rosenthal/citi-bike-stations
- The Open Bus. *Raw Data: New York City Bike Share Data* (supplemental station snapshots). https://www.theopenbus.com/raw-data.html
- Apache Spark. *PySpark 4.3.0: LogisticRegressionWithLBFGS*. https://spark.apache.org/docs/4.3.0/api/python/reference/api/pyspark.mllib.classification.LogisticRegressionWithLBFGS.html
- Apache Spark. *PySpark 4.3.0: DecisionTree*. https://spark.apache.org/docs/4.3.0/api/python/reference/api/pyspark.mllib.tree.DecisionTree.html
- Apache Spark. *PySpark 4.3.0: RDD-based Decision Trees*. https://spark.apache.org/docs/4.3.0/mllib-decision-tree.html

Web sources accessed 23 December 2026. The assignment requests a UCI dataset; this study instead uses the Citi Bike sources listed above, as described in the dataset section.

### Contributions

- **Soliman Elhassanein:** [TO FILL BEFORE SUBMITTING]
- **Kareen Yasser:** [TO FILL BEFORE SUBMITTING]"""
    )
)

nb["cells"] = cells
nb["metadata"]["kernelspec"] = {
    "display_name": "Python 3",
    "language": "python",
    "name": "python3",
}
path = "notebooks/spark_mllib_partition.ipynb"
nbf.write(nb, path)
print(f"wrote {path} with {len(cells)} cells")
