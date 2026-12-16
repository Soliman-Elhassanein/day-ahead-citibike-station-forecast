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

from pyspark.sql import functions as F

from .runtime import ROOT, save_json, session

DATASET = ROOT / "data/processed/training_data/v006"
OUT = ROOT / "data/interim/mllib_partition"
REPORTS = ROOT / "reports" / "mllib_partition"
SEED = 42
FRACTION = 0.037
TRAIN_FRACTION = 0.8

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


def main():
    parser = argparse.ArgumentParser(description=__doc__.partition("\n\n")[0])
    parser.add_argument("command", choices=["subsample", "verify", "prepare", "check"])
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
    print(f"{args.command} finished in {perf_counter() - start:.1f}s")


if __name__ == "__main__":
    main()
