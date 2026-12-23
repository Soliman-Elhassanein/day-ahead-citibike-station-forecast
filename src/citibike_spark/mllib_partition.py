"""Spark MLlib partition experiment: data collection and preparation.

Course assignment ``Spark_MLlib_Project_345882`` (study 002). Investigates how
the input-partition count affects preparation, training and evaluation time
plus predictive performance for two RDD-based ``pyspark.mllib`` classifiers,
using the station-hour data already prepared in study 001 (v006 export).

Study 001's v006 ``split=test`` is never read: the sealed-test discipline of
that study is preserved. The coursework subsample is drawn once from the
pooled ``train`` and ``validation`` splits, with a recorded method and seed,
per the assignment's subsample clause.

Subcommands:

* ``subsample`` (EXP-001): read the v006 train and validation splits, pool
  them, Bernoulli-sample once with a fixed seed, and write ~2M rows to
  ``data/interim/mllib_partition/subsample`` with a verification report
  (row counts, per-column nulls, class-balance proxy statistics).
* ``prepare``: derive the binary label (training-set 90th-percentile
  departures threshold), make the one-time seeded train/test split, and
  write the frozen prepared rows used to build the base RDDs.
* ``sweep``: the repeated partition-timing experiment (two mllib models,
  baseline + explicit repartition layouts, warm-up plus timed repetitions,
  raw results table, metrics, and Spark event-log evidence).

All full-scale stages read through Spark; nothing large is collected to the
driver. Only bounded aggregates are written to reports.
"""

import argparse
import json
import time
from time import perf_counter

from pyspark import StorageLevel
from pyspark.mllib.classification import LogisticRegressionWithLBFGS
from pyspark.mllib.linalg import Vectors
from pyspark.mllib.regression import LabeledPoint
from pyspark.mllib.tree import DecisionTree
from pyspark.sql import functions as F

from .runtime import ROOT, save_json, session
from .spark_bench import _scratch_root, stage_metrics

DATASET = ROOT / "data/processed/training_data/v006"
OUT = ROOT / "data/interim/mllib_partition"
REPORTS = ROOT / "reports" / "mllib_partition"
SEED = 42
FRACTION = 0.037
TRAIN_FRACTION = 0.8

# Sweep constants (see history/007-07-modeling.md; all fixed before timing).
THREADS = 8
DRIVER_MEMORY = "16g"
LAYOUTS = ("baseline", 1, 8, 16, 17)
REPS = 3
LR_SETTINGS = {"iterations": 20, "regParam": 0.01, "intercept": True}
TREE_SETTINGS = {
    "numClasses": 2,
    # Feature indices per FEATURES order: hour (0..23), day_of_week (1..7),
    # is_weekend (0/1), month (1..12). mllib categorical ranges are 0-based,
    # so day_of_week and month declare one extra, unused bin each.
    "categoricalFeaturesInfo": {0: 24, 1: 8, 2: 2, 3: 13},
    "impurity": "gini",
    "maxDepth": 6,
    "maxBins": 32,
}
SETTINGS_FILE = REPORTS / "model_settings.json"
RAW_FILE = REPORTS / "sweep_raw.jsonl"


def _event_dir():
    """Event-log directory for the sweep session (uncompressed, pre-created)."""
    event_dir = _scratch_root().parent / "mllib-events"
    event_dir.mkdir(parents=True, exist_ok=True)
    return event_dir


def sweep_session():
    """The fixed sweep session: local[8], 16g driver, event log enabled."""
    return session(
        threads=THREADS,
        memory=DRIVER_MEMORY,
        configs={
            "spark.eventLog.enabled": "true",
            "spark.eventLog.compress": "false",
            "spark.eventLog.dir": str(_event_dir()),
        },
    )


def base_rdds(spark):
    """The persisted LabeledPoint base RDDs, built once outside the timing."""
    order = list(FEATURES)

    def to_point(row):
        return LabeledPoint(
            float(row["label"]), Vectors.dense([float(row[name]) for name in order])
        )

    base = {}
    for split in ("train", "test"):
        frame = spark.read.parquet(str(OUT / f"split={split}"))
        rdd = frame.rdd.map(to_point).persist(StorageLevel.MEMORY_ONLY)
        base[split] = rdd
        print(f"{split} base: {rdd.count()} rows, {rdd.getNumPartitions()} partitions")
    return base


def _model_settings():
    if not SETTINGS_FILE.exists():
        raise FileNotFoundError(
            f"{SETTINGS_FILE} missing; run warmup first to freeze model settings"
        )
    return json.loads(SETTINGS_FILE.read_text())


def _metrics(counts):
    """Accuracy, per-class recall and balanced accuracy from pair counts."""
    tp = counts.get((1.0, 1.0), 0)
    tn = counts.get((0.0, 0.0), 0)
    fp = counts.get((0.0, 1.0), 0)
    fn = counts.get((1.0, 0.0), 0)
    n = tp + tn + fp + fn
    recall1 = tp / (tp + fn) if tp + fn else 0.0
    recall0 = tn / (tn + fp) if tn + fp else 0.0
    return {
        "accuracy": (tp + tn) / n,
        "recall_0": recall0,
        "recall_1": recall1,
        "balanced_accuracy": (recall0 + recall1) / 2,
        "counts": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
    }


def _predict_counts(model, rdd, threshold):
    if threshold is None:
        model.clearThreshold()
    else:
        model.setThreshold(float(threshold))
    return rdd.map(
        lambda p: (float(p.label), float(model.predict(p.features)))
    ).countByValue()


def warmup():
    """One untimed baseline run per model; freezes the LR threshold rule."""
    spark = sweep_session()
    base = base_rdds(spark)
    settings = {"lr": dict(LR_SETTINGS), "tree": dict(TREE_SETTINGS)}
    # Logistic regression at the default threshold.
    lr = LogisticRegressionWithLBFGS.train(base["train"], **LR_SETTINGS)
    counts = _predict_counts(lr, base["train"], 0.5)
    train_metrics = _metrics(counts)
    print("lr @0.5 train:", json.dumps(train_metrics))
    if train_metrics["recall_1"] < 0.05:
        # Predeclared rule (history/007): match the training positive rate.
        lr.clearThreshold()
        rates = (
            base["train"]
            .map(lambda p: float(lr.predict(p.features)))
            .takeSample(False, 100000, SEED)
        )
        rates.sort()
        rate = train_metrics["counts"]["tp"] + train_metrics["counts"]["fn"]
        rate = rate / base["train"].count()
        index = round((1 - rate) * len(rates)) - 1
        settings["lr"]["threshold"] = float(rates[max(index, 0)])
        print(f"lr threshold set to {settings['lr']['threshold']} (prior matching)")
    else:
        settings["lr"]["threshold"] = 0.5
    tree = DecisionTree.trainClassifier(base["train"], **TREE_SETTINGS)
    pairs = tree.predict(base["train"].map(lambda p: p.features)).zip(
        base["train"].map(lambda p: float(p.label))
    )
    counts = pairs.map(lambda pl: (pl[1], pl[0])).countByValue()
    print("tree train:", json.dumps(_metrics(dict(counts))))
    save_json(SETTINGS_FILE, settings)


def _run_cell(spark, base, model_name, layout, rep):
    """One timed (model, layout, repetition): returns the raw result row."""
    settings = _model_settings()[model_name]
    train_base, test_base = base["train"], base["test"]

    def rdd_for(base_rdd):
        if layout == "baseline":
            return base_rdd
        return base_rdd.repartition(layout)

    train_rep = rdd_for(train_base).persist(StorageLevel.MEMORY_ONLY)
    test_rep = rdd_for(test_base).persist(StorageLevel.MEMORY_ONLY)
    stage_evidence = {}
    try:
        start = perf_counter()
        w0 = time.time() * 1000
        train_count = train_rep.count()
        test_count = test_rep.count()
        prep_s = perf_counter() - start
        stage_evidence["prep"] = stage_metrics(_event_dir(), w0, time.time() * 1000)

        start = perf_counter()
        w1 = time.time() * 1000
        if model_name == "lr":
            model = LogisticRegressionWithLBFGS.train(train_rep, **LR_SETTINGS)
        else:
            model = DecisionTree.trainClassifier(train_rep, **TREE_SETTINGS)
        train_s = perf_counter() - start
        stage_evidence["train"] = stage_metrics(_event_dir(), w1, time.time() * 1000)

        start = perf_counter()
        w2 = time.time() * 1000
        if model_name == "lr":
            counts = _predict_counts(model, test_rep, settings.get("threshold"))
        else:
            pairs = model.predict(test_rep.map(lambda p: p.features)).zip(
                test_rep.map(lambda p: float(p.label))
            )
            counts = pairs.map(lambda pl: (pl[1], pl[0])).countByValue()
        eval_s = perf_counter() - start
        stage_evidence["eval"] = stage_metrics(_event_dir(), w2, time.time() * 1000)

        metrics = _metrics(counts)
        return {
            "model": model_name,
            "layout": layout,
            "rep": rep,
            "train_partitions": train_rep.getNumPartitions(),
            "test_partitions": test_rep.getNumPartitions(),
            "train_rows": train_count,
            "test_rows": test_count,
            "prep_s": round(prep_s, 3),
            "train_s": round(train_s, 3),
            "eval_s": round(eval_s, 3),
            "combined_s": round(prep_s + train_s + eval_s, 3),
            "settings": settings,
            "metrics": metrics,
            "spark_stages": stage_evidence,
        }
    finally:
        if layout != "baseline":
            train_rep.unpersist()
            test_rep.unpersist()


def sweep():
    """The repeated partition-timing experiment (EXP-002)."""
    spark = sweep_session()
    base = base_rdds(spark)
    done = set()
    if RAW_FILE.exists():
        for line in RAW_FILE.read_text().splitlines():
            if line.strip():
                row = json.loads(line)
                done.add((row["model"], str(row["layout"]), row["rep"]))
    with RAW_FILE.open("a") as raw:
        for model_name in ("lr", "tree"):
            for layout in LAYOUTS:
                for rep in range(1, REPS + 1):
                    if (model_name, str(layout), rep) in done:
                        print(f"skip {model_name} {layout} rep{rep} (done)")
                        continue
                    row = _run_cell(spark, base, model_name, layout, rep)
                    raw.write(json.dumps(row) + "\n")
                    raw.flush()
                    print(
                        f"{model_name} {layout} rep{rep}: "
                        f"prep {row['prep_s']}s train {row['train_s']}s "
                        f"eval {row['eval_s']}s ba {row['metrics']['balanced_accuracy']:.4f}"
                    )


# Identity columns and targets stay out of the feature vector. target_hour_ny
# is an identity column that doubles as a feature, so it is listed once, in
# FEATURES.
IDENTITY = ("station_id", "forecast_date_ny")
FEATURES = (
    "target_hour_ny",
    "day_of_week",
    "is_weekend",
    "month",
    "days_since_previous_holiday",
    "days_until_next_holiday",
    "days_until_next_summer_break",
    "days_since_previous_small_break",
    "days_until_next_small_break",
    "days_since_previous_medium_break",
    "days_until_next_medium_break",
    "days_since_previous_large_break",
    "days_until_next_large_break",
    "departures_mean_4w",
    "departures_variance_4w",
    "arrivals_mean_4w",
    "arrivals_variance_4w",
)

# Columns that carry the v006 NaN missing marker (data-understanding stage 5);
# they are the only ones needing imputation for the mllib models.
NAN_FEATURES = (
    "days_until_next_summer_break",
    "departures_mean_4w",
    "departures_variance_4w",
    "arrivals_mean_4w",
    "arrivals_variance_4w",
)


def _read_pool():
    """The pooled v006 train and validation splits (test is never read)."""
    spark = session()
    return spark.read.parquet(
        str(DATASET / "split=train"), str(DATASET / "split=validation")
    )


def subsample():
    """Draw the one-time Bernoulli subsample and write it with a report."""
    started = time.strftime("%Y-%m-%dT%H:%M:%S+00:00")
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "subsample"
    if target.exists():
        raise FileExistsError(f"{target} already exists; subsample is drawn once")
    frame = _read_pool()
    source_rows = frame.count()
    sampled = frame.sample(fraction=FRACTION, seed=SEED)
    sample_rows = sampled.count()
    kept = sampled.select(
        *IDENTITY, *FEATURES, "departures", "arrivals", "was_empty", "was_full"
    )
    kept.write.mode("error").parquet(str(target))
    nulls = (
        kept.select(
            [
                F.sum(F.col(name).isNull().cast("long")).alias(name)
                for name in (*FEATURES, "departures")
            ]
        )
        .first()
        .asDict()
    )
    stats = (
        kept.select(
            F.count(F.lit(1)).alias("rows"),
            F.avg("departures").alias("departures_mean"),
            F.stddev("departures").alias("departures_sd"),
            F.sum(F.col("departures").isNull().cast("long")).alias("departures_null"),
        )
        .first()
        .asDict()
    )
    report = {
        "dataset": str(DATASET),
        "method": "DataFrame.sample Bernoulli sampling, pooled train+validation, test never read",
        "seed": SEED,
        "fraction": FRACTION,
        "started": started,
        "source_rows": source_rows,
        "sample_rows": sample_rows,
        "expected_rows": round(source_rows * FRACTION),
        "columns": list(FEATURES) + ["departures", "arrivals", "was_empty", "was_full"],
        "nulls": nulls,
        "departures": stats,
        "output": str(target),
    }
    save_json(REPORTS / "subsample.json", report)
    print(json.dumps(report, indent=2)[:400])


def verify():
    """Stage-5 checks: duplicates, label balance, feature ranges, mllib API."""
    spark = session()
    frame = spark.read.parquet(str(OUT / "subsample"))
    rows = frame.count()
    duplicates = (
        frame.groupBy(*IDENTITY, "target_hour_ny")
        .count()
        .filter(F.col("count") > 1)
        .count()
    )
    # NaN (distinct from null) marks "no four-week history" and
    # "no next summer break in the data horizon" in the v006 design.
    nan_counts = (
        frame.select(
            [F.sum(F.isnan(F.col(name)).cast("long")).alias(name) for name in FEATURES]
        )
        .first()
        .asDict()
    )
    # Pre-check of the planned label rule on the whole subsample; the frozen
    # threshold is later computed on the split's training rows only.
    whole_threshold = frame.approxQuantile("departures", [0.9], 0.0)[0]
    positives = frame.filter(F.col("departures") > whole_threshold).count()
    ranges = frame.select(
        *[
            fn
            for pair in (
                (
                    F.min(name).alias(f"{name}_min"),
                    F.max(name).alias(f"{name}_max"),
                )
                for name in FEATURES
            )
            for fn in pair
        ]
    ).first()
    range_dict = {"rows": rows}
    for name in FEATURES:
        range_dict[name] = [float(ranges[f"{name}_min"]), float(ranges[f"{name}_max"])]
    report = {
        "rows": rows,
        "duplicate_keys": duplicates,
        "nan_counts": nan_counts,
        "whole_sample_p90_threshold": float(whole_threshold),
        "whole_sample_positives": positives,
        "whole_sample_positive_rate": positives / rows,
        "feature_ranges": range_dict,
    }
    # mllib RDD API availability (the recorded stage-4 blocker).
    from pyspark.mllib.classification import LogisticRegressionWithLBFGS
    from pyspark.mllib.linalg import Vectors
    from pyspark.mllib.regression import LabeledPoint

    toy = spark.sparkContext.parallelize(
        [
            LabeledPoint(0.0, Vectors.dense([0.0, 1.0])),
            LabeledPoint(1.0, Vectors.dense([1.0, 0.0])),
        ]
        * 8
    )
    model = LogisticRegressionWithLBFGS.train(toy)
    report["mllib_check"] = {
        "available": True,
        "classes": ["LogisticRegressionWithLBFGS", "LabeledPoint", "Vectors"],
        "toy_predictions": int(model.predict(Vectors.dense([1.0, 0.0]))) == 1
        and int(model.predict(Vectors.dense([0.0, 1.0]))) == 0,
    }
    save_json(REPORTS / "data_understanding.json", report)
    print(json.dumps(report, indent=2)[:600])


def _train_medians(train):
    """Median of the observed (non-NaN) values per NaN-bearing column.

    Computed on training rows only; the same values are applied unchanged
    to the test rows, per the assignment's fit-on-train rule.
    """
    medians = {}
    for name in NAN_FEATURES:
        observed = train.filter(~F.isnan(F.col(name)))
        medians[name] = float(observed.approxQuantile(name, [0.5], 0.0)[0])
    return medians


def prepare():
    """Derive the label, make the one-time split, and freeze prepared rows."""
    spark = session()
    frame = spark.read.parquet(str(OUT / "subsample"))
    rows = frame.count()
    # Threshold and imputation medians are computed on training rows only;
    # the split is drawn first so they never see test rows.
    splits = frame.randomSplit([TRAIN_FRACTION, 1 - TRAIN_FRACTION], seed=SEED)
    train, test = splits
    train_rows = train.count()
    test_rows = test.count()
    threshold_row = train.approxQuantile("departures", [0.9], 0.0)
    threshold = float(threshold_row[0])
    medians = _train_medians(train)
    imputed = [
        F.when(F.isnan(F.col(name)), F.lit(medians[name]))
        .otherwise(F.col(name))
        .alias(name)
        for name in NAN_FEATURES
    ]
    keep = [name for name in FEATURES if name not in NAN_FEATURES]
    features = keep + imputed
    label = (
        F.when(F.col("departures") > threshold, F.lit(1.0))
        .otherwise(F.lit(0.0))
        .alias("label")
    )
    train_out = OUT / "split=train"
    test_out = OUT / "split=test"
    for path in (train_out, test_out):
        if path.exists():
            raise FileExistsError(f"{path} already exists; split is made once")
    train.select(*IDENTITY, *features, label).write.mode("error").parquet(
        str(train_out)
    )
    test.select(*IDENTITY, *features, label).write.mode("error").parquet(str(test_out))
    prepared_train = train.select(*features, label)
    prepared_test = test.select(*features, label)
    balance = {}
    for name, split in (("train", prepared_train), ("test", prepared_test)):
        got = split.groupBy("label").count().orderBy("label").collect()
        balance[name] = {int(row.label): row["count"] for row in got}
    report = {
        "seed": SEED,
        "train_fraction": TRAIN_FRACTION,
        "subsample_rows": rows,
        "train_rows": train_rows,
        "test_rows": test_rows,
        "threshold": threshold,
        "threshold_rule": "train-set 90th percentile of departures (computed on train rows only)",
        "nan_imputation": {
            "rule": "train-set median of observed (non-NaN) values, applied unchanged to test",
            "medians": medians,
        },
        "class_balance": balance,
        "train_output": str(train_out),
        "test_output": str(test_out),
    }
    save_json(REPORTS / "prepared_split.json", report)
    print(json.dumps(report, indent=2)[:400])


def check():
    """Verify the frozen splits: completeness, disjointness, balance, NaN-free."""
    spark = session()
    train = spark.read.parquet(str(OUT / "split=train"))
    test = spark.read.parquet(str(OUT / "split=test"))
    train_rows = train.count()
    test_rows = test.count()
    subsample_rows = spark.read.parquet(str(OUT / "subsample")).count()
    train_keys = train.select(*IDENTITY, "target_hour_ny")
    test_keys = test.select(*IDENTITY, "target_hour_ny")
    overlap = train_keys.intersect(test_keys).count()
    balance = {}
    for name, split in (("train", train), ("test", test)):
        got = split.groupBy("label").count().orderBy("label").collect()
        balance[name] = {int(row.label): row["count"] for row in got}

    def nan_total(split):
        row = split.select(
            [
                F.sum((F.isnan(F.col(name)) | F.col(name).isNull()).cast("long")).alias(
                    name
                )
                for name in FEATURES
            ]
        ).first()
        return sum(row.asDict().values())

    report = {
        "train_rows": train_rows,
        "test_rows": test_rows,
        "subsample_rows": subsample_rows,
        "rows_complete": train_rows + test_rows == subsample_rows,
        "key_overlap_between_splits": overlap,
        "class_balance": balance,
        "nan_or_null_features_after_preparation": {
            "train": nan_total(train),
            "test": nan_total(test),
        },
    }
    save_json(REPORTS / "prepared_check.json", report)
    print(json.dumps(report, indent=2))


def _load_raw():
    if not RAW_FILE.exists():
        raise FileNotFoundError(f"{RAW_FILE} missing; run sweep first")
    return [
        json.loads(line) for line in RAW_FILE.read_text().splitlines() if line.strip()
    ]


def _by_cell(rows):
    """Group raw rows into (model, layout) cells in declared layout order."""
    cells = {}
    for row in rows:
        cells.setdefault((row["model"], str(row["layout"])), []).append(row)
    return {
        (model, str(layout)): cells[(model, str(layout))]
        for model in ("lr", "tree")
        for layout in LAYOUTS
        if (model, str(layout)) in cells
    }


def _median_spread(values):
    ordered = sorted(values)
    return {
        "median": round(ordered[len(ordered) // 2], 3),
        "min": round(min(values), 3),
        "max": round(max(values), 3),
    }


def _cell_summary(cell_rows):
    """Per-cell medians/spreads of timings, metrics, and stage evidence."""
    base = cell_rows[0]
    out = {
        "model": base["model"],
        "layout": base["layout"],
        "train_partitions": base["train_partitions"],
        "test_partitions": base["test_partitions"],
        "train_rows": base["train_rows"],
        "test_rows": base["test_rows"],
        "reps": len(cell_rows),
    }
    for key in ("prep_s", "train_s", "eval_s", "combined_s"):
        out[key] = _median_spread([row[key] for row in cell_rows])
    for key in ("accuracy", "balanced_accuracy", "recall_0", "recall_1"):
        out[key] = _median_spread([row["metrics"][key] for row in cell_rows])
    evidence = {}
    for phase in ("prep", "train", "eval"):
        tasks = [
            sum(stage["tasks"] for stage in row["spark_stages"][phase])
            for row in cell_rows
        ]
        shuffle = [
            sum(
                stage["shuffle_write_bytes"] + stage["shuffle_read_bytes"]
                for stage in row["spark_stages"][phase]
            )
            for row in cell_rows
        ]
        evidence[phase] = {
            "tasks": _median_spread(tasks),
            "shuffle_bytes": _median_spread(shuffle),
        }
    out["spark_stages"] = evidence
    return out


def summarize():
    """Summarize the sweep and render the three required plots."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cells = [_cell_summary(rows) for rows in _by_cell(_load_raw()).values()]
    save_json(
        REPORTS / "sweep_summary.json",
        {
            "grid": {"models": ["lr", "tree"], "layouts": list(LAYOUTS), "reps": REPS},
            "cells": cells,
        },
    )
    figures = REPORTS / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    names = {"lr": "Logistic regression (LBFGS)", "tree": "Decision tree"}
    positions = {"baseline": 7, 1: 1, 8: 8, 16: 16, 17: 17}

    def series(model, key, which):
        x, y, lo, hi = [], [], [], []
        for cell in cells:
            if cell["model"] != model:
                continue
            x.append(positions[cell["layout"]])
            y.append(cell[key][which])
            lo.append(cell[key]["min"])
            hi.append(cell[key]["max"])
        return x, y, lo, hi

    def time_plot(key, title, path):
        fig, ax = plt.subplots(figsize=(7, 4.2))
        for model, marker in (("lr", "o"), ("tree", "s")):
            x, y, lo, hi = series(model, key, "median")
            # series() follows LAYOUTS order, so index 0 is the baseline:
            # draw it unconnected, then join the explicit layouts only.
            line = None
            for part, fmt, fill in ((slice(1, None), marker + "-", None), (slice(0, 1), marker, "none")):
                bars = ax.errorbar(
                    x[part],
                    y[part],
                    yerr=[
                        [m - low for m, low in zip(y[part], lo[part], strict=True)],
                        [high - m for m, high in zip(y[part], hi[part], strict=True)],
                    ],
                    fmt=fmt,
                    capsize=3,
                    ms=8 if fill else 6,
                    color=line,
                    markerfacecolor=fill,
                    label=names[model] + (", baseline" if fill else ""),
                )
                line = bars[0].get_color()
        ax.set_xlabel("Input partitions (hollow marker = unchanged baseline, 7)")
        ax.set_ylabel("Seconds (median, min to max)")
        ax.set_title(title)
        ax.legend()
        fig.tight_layout()
        fig.savefig(path, dpi=150)
        plt.close(fig)

    time_plot(
        "train_s", "Training time vs input partitions", figures / "train_time.png"
    )
    time_plot(
        "combined_s",
        "Combined measured time vs input partitions",
        figures / "combined_time.png",
    )

    fig, ax = plt.subplots(figsize=(7, 4.2))
    for model, marker in (("lr", "o"), ("tree", "s")):
        for key, style in (
            ("balanced_accuracy", "-"),
            ("recall_0", "--"),
            ("recall_1", ":"),
        ):
            x, y, _, _ = series(model, key, "median")
            (line,) = ax.plot(
                x[1:],
                y[1:],
                style,
                marker=marker,
                ms=4,
                label=f"{names[model]} {key.replace('_', ' ')}",
            )
            ax.plot(x[0], y[0], marker, ms=9, mfc="none", color=line.get_color())
    ax.set_xlabel("Input partitions (hollow marker = unchanged baseline, 7)")
    ax.set_ylabel("Score")
    ax.set_title("Predictive performance vs input partitions")
    ax.set_ylim(0.4, 1.0)
    ax.legend(fontsize=8, ncol=2)
    fig.tight_layout()
    fig.savefig(figures / "predictive_performance.png", dpi=150)
    plt.close(fig)
    print(f"summary cells: {len(cells)}; figures written to {figures}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.partition("\n\n")[0])
    parser.add_argument(
        "command",
        choices=[
            "subsample",
            "verify",
            "prepare",
            "check",
            "warmup",
            "sweep",
            "summarize",
        ],
    )
    args = parser.parse_args()
    start = perf_counter()
    if args.command == "subsample":
        subsample()
    elif args.command == "verify":
        verify()
    elif args.command == "prepare":
        prepare()
    elif args.command == "check":
        check()
    elif args.command == "warmup":
        warmup()
    elif args.command == "sweep":
        sweep()
    elif args.command == "summarize":
        summarize()
    print(f"{args.command} finished in {perf_counter() - start:.1f}s")


if __name__ == "__main__":
    main()
