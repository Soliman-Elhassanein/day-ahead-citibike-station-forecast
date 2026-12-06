"""Feature importance of the Spark-trained models on the validation split.

* ``permutation``: Spark permutes one feature, or one group of related
  features, across every validation row and rescores the shortlisted models
  with the same GPU scorer as ``spark_gpu score``. Importance is the rise in
  mean MAE over departures and arrivals. Its 95% interval resamples whole
  forecast dates, paired with the unpermuted score.
* ``xgboost``: native gain, cover and split counts of the EXP-035 boosters,
  and mean |TreeSHAP| contributions over the full validation split, computed
  in Spark ``mapInPandas`` with the boosters on the GPU.

The test split is never read.
"""

import argparse
import json
import os
from time import perf_counter

import numpy as np
from pyspark import StorageLevel
from pyspark.sql import Window
from pyspark.sql import functions as F
from pyspark.sql import types as T

from .model_grid import FEATURES, TARGETS
from .nn_eval import file_sha256
from .runtime import OUTPUT, ROOT, bounded_rows, save_json, session
from .spark_gpu import (
    BOOTSTRAP_REPS,
    DATASET,
    MODELS,
    SEED,
    _read,
    add_predictions,
    candidates,
    describe_candidates,
    runtime_versions,
)

REPORTS = ROOT / "reports/modeling/feature_importance"
INDEXED = OUTPUT / "feature_importance_validation_indexed"
SPLIT = "validation"
MODEL_NAMES = ("spark_trackB_nb_median", "spark_trackA_ensemble", "xgboost_spark_gpu")
KEYS = ("station_id", "forecast_date_ny", "target_hour_ny")

SCHOOL_BREAKS = tuple(
    f"days_{direction}_{size}_break"
    for size in ("small", "medium", "large")
    for direction in ("since_previous", "until_next")
)
# Related features are also permuted together, so correlated partners
# (for example a mean and its variance) cannot stand in for each other.
GROUPS = {
    "hour": ("target_hour_ny",),
    "weekday_and_weekend": ("day_of_week", "is_weekend"),
    "month": ("month",),
    "federal_holidays": ("days_since_previous_holiday", "days_until_next_holiday"),
    "summer_break": ("days_until_next_summer_break",),
    "school_breaks": SCHOOL_BREAKS,
    "departure_history": ("departures_mean_4w", "departures_variance_4w"),
    "arrival_history": ("arrivals_mean_4w", "arrivals_variance_4w"),
    "all_history": tuple(f"{t}_{s}_4w" for t in TARGETS for s in ("mean", "variance")),
}
GROUPS["all_calendar"] = tuple(f for f in FEATURES if f not in GROUPS["all_history"])


def indexed_split(spark, seed=SEED):
    """Write the split once with two random orderings of all rows.

    ``_row`` and ``_donor`` are both 0..n-1 positions under different hash
    orders. Giving row ``_row = i`` the features of the row with
    ``_donor = i`` applies one uniform random permutation to the rows.
    """
    if not (INDEXED / "_SUCCESS").exists():
        frame = _read(spark, DATASET / f"split={SPLIT}")
        tie_break = [F.col(k) for k in KEYS]
        for name, salt in (("_row", seed), ("_donor", seed + 1)):
            order = Window.orderBy(F.xxhash64(*KEYS, F.lit(salt)), *tie_break)
            frame = frame.withColumn(name, F.row_number().over(order) - 1)
        frame.repartition(16, "_row").write.mode("overwrite").parquet(str(INDEXED))
    return _read(spark, INDEXED)


def permute(frame, columns):
    """Replace ``columns`` with the values of each row's donor row."""
    donor = frame.select(F.col("_donor").alias("_row"), *columns)
    return frame.drop(*columns).join(donor, "_row")


def _date_errors(frame, names):
    exprs = [F.count(F.lit(1)).alias("n")]
    for name in names:
        for t in TARGETS:
            exprs.append(F.sum(F.abs(F.col(f"{name}.{t}") - F.col(t))).alias(f"{name}__{t}__abs"))
    rows = bounded_rows(frame.groupBy("forecast_date_ny").agg(*exprs), 1000)
    return {row.pop("forecast_date_ny"): row for row in rows}


def importance_bootstrap(base, permuted, names, reps=BOOTSTRAP_REPS, seed=SEED):
    """Rise in mean MAE after permutation, with a date-clustered 95% interval.

    ``base`` and ``permuted`` map forecast date -> per-date row count and
    absolute-error sums. The same date draws are used for every model.
    """
    if base.keys() != permuted.keys():
        raise ValueError("Permuted scoring lost or added forecast dates")
    dates = sorted(base)
    n = np.array([base[d]["n"] for d in dates], dtype=np.float64)
    if not np.array_equal(n, [permuted[d]["n"] for d in dates]):
        raise ValueError("Permuted scoring changed the rows per date")
    draws = np.random.default_rng(seed).integers(0, len(dates), size=(reps, len(dates)))
    rows = n[draws].sum(axis=1) * len(TARGETS)
    out = {}
    for name in names:
        diff = {
            t: np.array(
                [permuted[d][f"{name}__{t}__abs"] - base[d][f"{name}__{t}__abs"] for d in dates]
            )
            for t in TARGETS
        }
        total = sum(diff.values())
        boot = total[draws].sum(axis=1) / rows
        low, high = np.percentile(boot, [2.5, 97.5])
        base_mae = sum(base[d][f"{name}__{t}__abs"] for d in dates for t in TARGETS) / (
            n.sum() * len(TARGETS)
        )
        rise = float(total.sum() / (n.sum() * len(TARGETS)))
        out[name] = {
            "mae_rise": rise,
            "mae_rise_ci95": {"low": float(low), "high": float(high)},
            "relative_rise": rise / base_mae,
            "per_target_mae_rise": {t: float(diff[t].sum() / n.sum()) for t in TARGETS},
        }
    return out


def permutation(spark):
    started = perf_counter()
    chosen = {name: candidates(SPLIT)[name] for name in MODEL_NAMES}
    frame = indexed_split(spark).persist(StorageLevel.DISK_ONLY)
    rows = frame.count()
    check = frame.agg(
        F.countDistinct("_row").alias("rows"),
        F.countDistinct("_donor").alias("donors"),
        F.min("_row").alias("row_min"),
        F.max("_row").alias("row_max"),
        F.sum((F.col("_row") == F.col("_donor")).cast("long")).alias("fixed_points"),
    ).first()
    if not (
        check.rows == check.donors == rows and check.row_min == 0 and check.row_max == rows - 1
    ):
        raise ValueError(f"Row positions are not a permutation of 0..{rows - 1}: {check}")

    base = _date_errors(add_predictions(frame, chosen), MODEL_NAMES)
    if sum(r["n"] for r in base.values()) != rows:
        raise ValueError("Unpermuted scoring lost rows")
    base_mae = {
        name: sum(r[f"{name}__{t}__abs"] for r in base.values() for t in TARGETS)
        / (rows * len(TARGETS))
        for name in MODEL_NAMES
    }
    print(f"unpermuted MAE: {base_mae}", flush=True)

    passes = {**{f: (f,) for f in FEATURES}, **GROUPS}
    results = {}
    for label, columns in passes.items():
        pass_started = perf_counter()
        permuted = permute(frame, list(columns))
        moved = permuted.agg(
            F.count(F.lit(1)).alias("rows"),
            *(F.sum(F.when(~F.isnan(c), F.col(c).cast("double"))).alias(c) for c in columns),
        ).first()
        original = frame.agg(
            *(F.sum(F.when(~F.isnan(c), F.col(c).cast("double"))).alias(c) for c in columns)
        ).first()
        if moved["rows"] != rows or any(
            not np.isclose(moved[c] or 0.0, original[c] or 0.0, rtol=1e-9) for c in columns
        ):
            raise ValueError(f"Permutation of {label} changed the column contents")
        scored = _date_errors(add_predictions(permuted, chosen), MODEL_NAMES)
        results[label] = {
            "features": list(columns),
            "kind": "single" if label in FEATURES else "group",
            "models": importance_bootstrap(base, scored, MODEL_NAMES),
            "seconds": round(perf_counter() - pass_started, 1),
        }
        summary = {m: round(v["mae_rise"], 5) for m, v in results[label]["models"].items()}
        print(f"{label}: {summary} ({results[label]['seconds']} s)", flush=True)
        save_json(REPORTS / "exp037_permutation_importance.partial.json", results)
    frame.unpersist()

    report = {
        "experiment": "EXP-037",
        "split": SPLIT,
        "rows": rows,
        "dates": len(base),
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "candidates": describe_candidates(chosen),
        "method": (
            "One uniform random permutation of all validation rows (xxhash64 orders, seed 42/43) "
            "applied to the listed columns; all other columns stay in place. Importance = permuted "
            "mean MAE minus unpermuted mean MAE over departures and arrivals."
        ),
        "permutation_fixed_points": int(check.fixed_points),
        "uncertainty": f"{BOOTSTRAP_REPS} paired bootstrap resamples of whole forecast dates, seed {SEED}",
        "repeats": 1,
        "unpermuted_mean_mae": base_mae,
        "results": results,
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp037_permutation_importance.json", report)
    (REPORTS / "exp037_permutation_importance.partial.json").unlink(missing_ok=True)
    return {"unpermuted_mean_mae": base_mae, "seconds": report["seconds"]}


def _booster_names(booster):
    names = booster.feature_names
    return list(names) if names else [f"f{i}" for i in range(len(FEATURES))]


def xgboost_importance(spark):
    from xgboost.spark import SparkXGBRegressorModel

    started = perf_counter()
    boosters = {
        t: SparkXGBRegressorModel.load(str(MODELS / f"EXP-035-xgboost-{t}")).get_booster()
        for t in TARGETS
    }
    native = {}
    for t, booster in boosters.items():
        names = dict(zip(_booster_names(booster), FEATURES, strict=True))
        native[t] = {
            kind: {
                feature: float(booster.get_score(importance_type=kind).get(raw, 0.0))
                for raw, feature in names.items()
            }
            for kind in ("total_gain", "gain", "total_cover", "weight")
        }
    raw = {t: bytes(booster.save_raw("json")) for t, booster in boosters.items()}
    shared = spark.sparkContext.broadcast(raw)
    features = list(FEATURES)
    fields = ["rows"] + [
        f"{t}__{f}__{s}" for t in TARGETS for f in (*features, "bias") for s in ("abs", "sum")
    ]

    def contributions(batches):
        import pandas as pd
        import xgboost as xgb

        models = {}
        for t, model_bytes in shared.value.items():
            booster = xgb.Booster()
            booster.load_model(bytearray(model_bytes))
            booster.set_param({"device": "cuda"})
            models[t] = booster
        totals = np.zeros(len(fields))
        for batch in batches:
            x = batch[features].to_numpy(dtype=np.float32)
            matrix = xgb.DMatrix(
                x, missing=np.nan, feature_names=_booster_names(models[TARGETS[0]])
            )
            values = [len(x)]
            for t in TARGETS:
                contrib = models[t].predict(matrix, pred_contribs=True)
                for j in range(contrib.shape[1]):
                    values += [np.abs(contrib[:, j]).sum(), contrib[:, j].sum()]
            totals += np.array(values)
        yield pd.DataFrame([totals], columns=fields)

    schema = T.StructType([T.StructField(f, T.DoubleType()) for f in fields])
    frame = _read(spark, DATASET / f"split={SPLIT}").select(*features)
    totals = frame.mapInPandas(contributions, schema).agg(*(F.sum(f).alias(f) for f in fields))
    total = bounded_rows(totals, 1)[0]
    rows = int(total["rows"])
    shap = {
        t: {
            f: {
                "mean_abs": total[f"{t}__{f}__abs"] / rows,
                "mean": total[f"{t}__{f}__sum"] / rows,
            }
            for f in (*features, "bias")
        }
        for t in TARGETS
    }
    report = {
        "experiment": "EXP-037",
        "split": SPLIT,
        "rows": rows,
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "models": {t: str((MODELS / f"EXP-035-xgboost-{t}").relative_to(ROOT)) for t in TARGETS},
        "native_importance": native,
        "shap_log_scale_note": (
            "count:poisson boosters: TreeSHAP contributions are on the log-rate (margin) scale"
        ),
        "tree_shap": shap,
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp037_xgboost_importance.json", report)
    return {"rows": rows, "seconds": report["seconds"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stage", choices=("permutation", "xgboost"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    os.environ["PYTHONPATH"] = os.pathsep.join(
        filter(None, (str(ROOT / "src"), os.environ.get("PYTHONPATH")))
    )
    spark = session(threads=args.threads, gpu=True)
    spark.conf.set("spark.sql.execution.arrow.maxRecordsPerBatch", "200000")
    stage = {"permutation": permutation, "xgboost": xgboost_importance}[args.stage]
    print(json.dumps(stage(spark), indent=2, default=str), flush=True)


if __name__ == "__main__":
    main()
