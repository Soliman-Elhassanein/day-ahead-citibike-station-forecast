"""Feature importance of the Spark-trained models on the validation split.

Stages (all read only the validation split; the test split is never read):

* ``permutation`` (EXP-037): Spark permutes one feature, or one group of
  related features, across every validation row and rescores the shortlisted
  models with the same GPU scorer as ``spark_gpu score``. Importance is the
  rise in mean MAE over departures and arrivals, with a 95% interval from
  resampling whole forecast dates, paired with the unpermuted score.
* ``xgboost`` (EXP-037): native gain, cover and split counts of the EXP-035
  boosters, and mean |TreeSHAP| over the full split, in Spark ``mapInPandas``
  with the boosters on the GPU.
* ``conditional`` (EXP-038): conditional permutation importance (Chamma et
  al. 2023). GPU ``xgboost.spark`` regressors predict each feature from the
  other 16 on the train split; only the residual is permuted, so the
  replacement stays consistent with the row's other inputs.
* ``regimes`` (EXP-042): the EXP-037 permutation repeated for six model
  columns (including the three Track A seeds), with errors kept per date and
  hour so the importance can be read on holidays, breaks, weekends, rush
  hours, nights and each month, and compared across models.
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
    xgboost_paths,
)

REPORTS = ROOT / "reports/modeling/feature_importance"
INDEXED = OUTPUT / "feature_importance_validation_indexed"
CONDITIONAL_BASE = OUTPUT / "feature_importance_validation_conditional"
CONDITIONAL_MODELS = MODELS / "EXP-038-conditional"
CELLS = OUTPUT / "feature_importance_cells"
SPLIT = "validation"
MODEL_NAMES = ("spark_trackB_nb_median", "spark_trackA_ensemble", "xgboost_spark_gpu")
STABILITY_MODELS = (
    *MODEL_NAMES,
    "spark_trackA_seed42",
    "spark_trackA_seed123",
    "spark_trackA_seed777",
)
KEYS = ("station_id", "forecast_date_ny", "target_hour_ny")
CONDITIONAL_TRAIN_FRACTION = 0.25
AUX_PARAMS = {
    "objective": "reg:squarederror",
    "tree_method": "hist",
    "device": "cuda",
    "max_depth": 8,
    "learning_rate": 0.1,
    "n_estimators": 200,
    "max_bin": 256,
    "random_state": SEED,
}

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
PASSES = {**{f: (f,) for f in FEATURES}, **GROUPS}
ACTIVE_BREAKS = (
    "days_until_next_small_break",
    "days_until_next_medium_break",
    "days_until_next_large_break",
    "days_until_next_summer_break",
)
RUSH_HOURS = (7, 8, 9, 17, 18, 19)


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


def check_permutation(frame):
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
    return rows, int(check.fixed_points)


def permute(frame, columns):
    """Replace ``columns`` with the values of each row's donor row."""
    donor = frame.select(F.col("_donor").alias("_row"), *columns)
    return frame.drop(*columns).join(donor, "_row")


def _nan_sums(frame, columns):
    return frame.agg(
        F.count(F.lit(1)).alias("_rows"),
        *(F.sum(F.when(~F.isnan(c), F.col(c).cast("double"))).alias(c) for c in columns),
    ).first()


def check_permuted(original, permuted, columns, label):
    """A permutation keeps the row count and every column's non-NaN sum."""
    before, after = _nan_sums(original, columns), _nan_sums(permuted, columns)
    if after["_rows"] != before["_rows"] or any(
        not np.isclose(after[c] or 0.0, before[c] or 0.0, rtol=1e-9) for c in columns
    ):
        raise ValueError(f"Permutation of {label} changed the column contents")


def cell_errors(frame, names):
    """Row count and absolute-error sums per (forecast date, local hour).

    The hour key is ``_cell_hour`` when present: an unpermuted copy of the
    row's own hour, so passes that permute ``target_hour_ny`` keep every row in
    its original cell.
    """
    hour = "_cell_hour" if "_cell_hour" in frame.columns else "target_hour_ny"
    exprs = [F.count(F.lit(1)).alias("n")]
    for name in names:
        for t in TARGETS:
            exprs.append(F.sum(F.abs(F.col(f"{name}.{t}") - F.col(t))).alias(f"{name}__{t}__abs"))
    rows = bounded_rows(
        frame.groupBy("forecast_date_ny", F.col(hour).alias("_hour")).agg(*exprs), 10000
    )
    return {(row.pop("forecast_date_ny"), int(row.pop("_hour"))): row for row in rows}


def scoring_jobs(chosen):
    """Split candidates so each Spark job runs one kind of Python UDF.

    Chaining the xgboost.spark predict UDF and the network UDF in one task can
    block both Arrow pipes (seen as a hung task and as a worker socket timeout),
    so XGBoost and the networks are scored in separate jobs.
    """
    xgb = {n: c for n, c in chosen.items() if c[0] == "xgboost"}
    rest = {n: c for n, c in chosen.items() if c[0] != "xgboost"}
    return [part for part in (rest, xgb) if part]


def merge_cells(parts):
    """Merge per-cell sums from separate scoring jobs over the same rows."""
    if len({frozenset(cells) for cells in parts}) > 1:
        raise ValueError("Scoring jobs returned different cells")
    merged = {}
    for cells in parts:
        for key, row in cells.items():
            target = merged.setdefault(key, {"n": row["n"]})
            if target["n"] != row["n"]:
                raise ValueError(f"Scoring jobs disagree on the rows in cell {key}")
            target.update(row)
    return merged


def score_cells(frame, chosen):
    """Per-cell absolute errors for every candidate, one UDF kind per Spark job."""
    return merge_cells(
        [cell_errors(add_predictions(frame, part), list(part)) for part in scoring_jobs(chosen)]
    )


def per_date(cells, keep=None):
    """Collapse (date, hour) cells to per-date sums, keeping cells where ``keep`` is true."""
    out = {}
    for (day, hour), row in cells.items():
        if keep is not None and not keep(day, hour):
            continue
        target = out.setdefault(day, dict.fromkeys(row, 0.0))
        for key, value in row.items():
            target[key] += value
    return out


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
            "base_mae": float(base_mae),
            "per_target_mae_rise": {t: float(diff[t].sum() / n.sum()) for t in TARGETS},
        }
    return out


def mean_mae(cells, names):
    rows = sum(r["n"] for r in cells.values())
    return {
        name: sum(r[f"{name}__{t}__abs"] for r in cells.values() for t in TARGETS)
        / (rows * len(TARGETS))
        for name in names
    }


def run_passes(frame, chosen, passes, replace, tag, check=True):
    """Score the unchanged frame and one replaced frame per pass; return cells.

    ``replace(frame, columns)`` returns the frame with ``columns`` replaced.
    Cells are cached under ``data/interim`` so an interrupted run resumes.
    """
    names = list(chosen)
    cache = CELLS / f"{tag}.json"
    stored = json.loads(cache.read_text()) if cache.exists() else {}

    def decode(value):
        return {(d, int(h)): row for d, h, row in value}

    def encode(cells):
        return [[d, h, row] for (d, h), row in cells.items()]

    if "__base__" in stored:
        base = decode(stored["__base__"])
    else:
        base = score_cells(frame, chosen)
        stored["__base__"] = encode(base)
        save_json(cache, stored)
    print(f"{tag} unchanged MAE: {mean_mae(base, names)}", flush=True)
    results = {}
    for label, columns in passes.items():
        if label in stored:
            results[label] = decode(stored[label])
            continue
        started = perf_counter()
        changed = replace(frame, list(columns))
        if check:
            check_permuted(frame, changed, columns, label)
        results[label] = score_cells(changed, chosen)
        stored[label] = encode(results[label])
        save_json(cache, stored)
        rise = {
            m: round(v["mae_rise"], 5)
            for m, v in importance_bootstrap(
                per_date(base), per_date(results[label]), names
            ).items()
        }
        print(f"{tag} {label}: {rise} ({perf_counter() - started:.1f} s)", flush=True)
    return base, results


def _pass_results(base, results, names):
    return {
        label: {
            "features": list(PASSES[label]),
            "kind": "single" if label in FEATURES else "group",
            "models": importance_bootstrap(per_date(base), per_date(cells), names),
        }
        for label, cells in results.items()
    }


def permutation(spark):
    started = perf_counter()
    chosen = {name: candidates(SPLIT)[name] for name in MODEL_NAMES}
    frame = indexed_split(spark).persist(StorageLevel.DISK_ONLY)
    rows, fixed_points = check_permutation(frame)
    base, results = run_passes(frame, chosen, PASSES, permute, "exp037_permutation")
    frame.unpersist()
    report = {
        "experiment": "EXP-037",
        "split": SPLIT,
        "rows": rows,
        "dates": len(per_date(base)),
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "candidates": describe_candidates(chosen),
        "method": (
            "One uniform random permutation of all validation rows (xxhash64 orders, seed 42/43) "
            "applied to the listed columns; all other columns stay in place. Importance = permuted "
            "mean MAE minus unpermuted mean MAE over departures and arrivals."
        ),
        "permutation_fixed_points": fixed_points,
        "uncertainty": f"{BOOTSTRAP_REPS} paired bootstrap resamples of whole forecast dates, seed {SEED}",
        "repeats": 1,
        "unpermuted_mean_mae": mean_mae(base, MODEL_NAMES),
        "results": _pass_results(base, results, MODEL_NAMES),
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp037_permutation_importance.json", report)
    return {"unpermuted_mean_mae": report["unpermuted_mean_mae"], "seconds": report["seconds"]}


# --- EXP-038: conditional permutation importance ---------------------------------


def _aux_column(feature):
    return f"_nu__{feature}"


def conditional_base(spark, frame):
    """Validation rows plus each feature's prediction from the other 16 inputs.

    One GPU XGBoost regressor per feature, fitted with ``xgboost.spark`` on a
    seeded 25% sample of train rows where that feature is observed.
    """
    from xgboost.spark import SparkXGBRegressor, SparkXGBRegressorModel

    train = _read(spark, DATASET / "split=train").where(
        F.pmod(F.xxhash64(*KEYS, F.lit(SEED)), F.lit(100)) < int(CONDITIONAL_TRAIN_FRACTION * 100)
    )
    fits = {}
    for feature in FEATURES:
        path = CONDITIONAL_MODELS / feature
        if not (path / "metadata").exists():
            started = perf_counter()
            estimator = SparkXGBRegressor(
                features_col=[f for f in FEATURES if f != feature],
                label_col=feature,
                prediction_col=_aux_column(feature),
                num_workers=1,
                missing=float("nan"),
                **AUX_PARAMS,
            )
            estimator.fit(train.where(~F.isnan(feature))).write().overwrite().save(str(path))
            fits[feature] = round(perf_counter() - started, 1)
            print(f"aux model {feature}: {fits[feature]} s", flush=True)
    if not (CONDITIONAL_BASE / "_SUCCESS").exists():
        out = frame
        for feature in FEATURES:
            out = SparkXGBRegressorModel.load(str(CONDITIONAL_MODELS / feature)).transform(out)
        out.write.mode("overwrite").parquet(str(CONDITIONAL_BASE))
    return _read(spark, CONDITIONAL_BASE), fits


def feature_bounds(spark):
    """Train range of each feature and whether its observed values are all integers."""
    train = _read(spark, DATASET / "split=train")
    exprs = []
    for f in FEATURES:
        observed = F.when(~F.isnan(f), F.col(f).cast("double"))
        exprs += [
            F.min(observed).alias(f"{f}__min"),
            F.max(observed).alias(f"{f}__max"),
            F.sum((observed != F.floor(observed)).cast("long")).alias(f"{f}__fractional"),
        ]
    row = train.agg(*exprs).first()
    return {
        f: {
            "min": float(row[f"{f}__min"]),
            "max": float(row[f"{f}__max"]),
            "integer": not row[f"{f}__fractional"],
        }
        for f in FEATURES
    }


def conditional_replace(bounds):
    """Replace each listed column by its prediction plus the donor row's residual.

    Missing values stay missing. A donor with a missing value contributes a zero
    residual. Integer features are rounded, and all values are clipped to the
    train range.
    """

    def replace(frame, columns):
        out = frame
        for f in columns:
            nu = F.col(_aux_column(f)).cast("double")
            out = out.withColumn("_res", F.when(~F.isnan(f), F.col(f).cast("double") - nu))
            donor = out.select(F.col("_donor").alias("_row"), F.col("_res").alias("_res_donor"))
            value = nu + F.coalesce(F.col("_res_donor"), F.lit(0.0))
            if bounds[f]["integer"]:
                value = F.round(value)
            value = F.least(F.greatest(value, F.lit(bounds[f]["min"])), F.lit(bounds[f]["max"]))
            out = (
                out.join(donor, "_row")
                .withColumn(
                    f, F.when(F.isnan(f), F.lit(float("nan"))).otherwise(value).cast("float")
                )
                .drop("_res", "_res_donor")
            )
        return out

    return replace


def conditional(spark):
    started = perf_counter()
    chosen = {name: candidates(SPLIT)[name] for name in MODEL_NAMES}
    indexed = indexed_split(spark)
    rows, fixed_points = check_permutation(indexed)
    frame, fits = conditional_base(spark, indexed)
    frame = frame.persist(StorageLevel.DISK_ONLY)
    bounds = feature_bounds(spark)

    fit_exprs = []
    for f in FEATURES:
        observed = ~F.isnan(f)
        x, nu = F.col(f).cast("double"), F.col(_aux_column(f)).cast("double")
        fit_exprs += [
            F.sum(F.when(observed, (x - nu) * (x - nu))).alias(f"{f}__sse"),
            F.sum(F.when(observed, x)).alias(f"{f}__sum"),
            F.sum(F.when(observed, x * x)).alias(f"{f}__sq"),
            F.count(F.when(observed, 1)).alias(f"{f}__n"),
        ]
    fit_row = frame.agg(*fit_exprs).first()
    aux_fit = {}
    for f in FEATURES:
        n = fit_row[f"{f}__n"]
        sst = fit_row[f"{f}__sq"] - fit_row[f"{f}__sum"] ** 2 / n
        aux_fit[f] = {
            "observed_rows": int(n),
            "missing_rows": rows - int(n),
            "validation_r2": 1.0 - fit_row[f"{f}__sse"] / sst if sst > 0 else None,
            "residual_rmse": float(np.sqrt(fit_row[f"{f}__sse"] / n)),
        }

    passes = {f: (f,) for f in FEATURES}
    base, results = run_passes(
        frame, chosen, passes, conditional_replace(bounds), "exp038_conditional", check=False
    )
    frame.unpersist()
    report = {
        "experiment": "EXP-038",
        "split": SPLIT,
        "rows": rows,
        "dates": len(per_date(base)),
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "candidates": describe_candidates(chosen),
        "method": (
            "Conditional permutation importance (Chamma, Engemann & Thirion 2023): x_j is replaced "
            "by nu_j(x_-j) + r_donor, where nu_j is a GPU xgboost.spark regressor of x_j on the "
            "other 16 inputs and r_donor is the residual of the EXP-037 donor row. Integer "
            "features are rounded; values are clipped to the train range; missing stays missing."
        ),
        "aux_model": {
            "params": AUX_PARAMS,
            "train_fraction": CONDITIONAL_TRAIN_FRACTION,
            "train_sample": "pmod(xxhash64(station_id, forecast_date_ny, target_hour_ny, 42), 100) < 25",
            "fit_seconds": fits,
            "paths": {f: str((CONDITIONAL_MODELS / f).relative_to(ROOT)) for f in FEATURES},
        },
        "aux_fit": aux_fit,
        "feature_bounds": bounds,
        "permutation_fixed_points": fixed_points,
        "uncertainty": f"{BOOTSTRAP_REPS} paired bootstrap resamples of whole forecast dates, seed {SEED}",
        "unchanged_mean_mae": mean_mae(base, MODEL_NAMES),
        "results": _pass_results(base, results, MODEL_NAMES),
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp038_conditional_importance.json", report)
    return {"unchanged_mean_mae": report["unchanged_mean_mae"], "seconds": report["seconds"]}


# --- EXP-042: importance by regime and across models ----------------------------


def date_attributes(frame):
    rows = bounded_rows(
        frame.groupBy("forecast_date_ny").agg(
            F.max("is_weekend").alias("weekend"),
            F.max("month").alias("month"),
            F.max((F.col("days_until_next_holiday") == 0).cast("int")).alias("holiday"),
            F.max(F.greatest(*((F.col(c) == 0).cast("int") for c in ACTIVE_BREAKS))).alias(
                "school_break"
            ),
        ),
        1000,
    )
    return {
        r["forecast_date_ny"]: {
            "weekend": bool(r["weekend"]),
            "month": int(r["month"]),
            "holiday": bool(r["holiday"]),
            "school_break": bool(r["school_break"]),
        }
        for r in rows
    }


def regimes(attributes):
    """Named subsets of (date, hour) cells. Calendar regimes are whole dates."""

    def on(test):
        return lambda day, hour: test(attributes[day], hour)

    out = {
        "all": None,
        "federal_holiday": on(lambda d, h: d["holiday"]),
        "school_or_summer_break": on(lambda d, h: d["school_break"]),
        "weekend": on(lambda d, h: d["weekend"]),
        "regular_weekday": on(lambda d, h: not (d["weekend"] or d["holiday"] or d["school_break"])),
        "rush_hours": on(lambda d, h: h in RUSH_HOURS),
        "night_0_5": on(lambda d, h: h <= 5),
    }
    for month in range(1, 13):
        out[f"month_{month:02d}"] = on(lambda d, h, m=month: d["month"] == m)
    return out


def rank_agreement(results, names):
    """Spearman correlation of the 17 single-feature importances between models."""
    singles = [label for label in results if label in FEATURES]

    def ranks(name):
        values = np.array([results[label]["models"][name]["mae_rise"] for label in singles])
        order = values.argsort()
        out = np.empty(len(values))
        out[order] = np.arange(len(values))
        return out, [singles[i] for i in order[::-1][:5]]

    ranked = {name: ranks(name) for name in names}
    matrix = {
        a: {b: float(np.corrcoef(ranked[a][0], ranked[b][0])[0, 1]) for b in names} for a in names
    }
    return {"spearman": matrix, "top5": {name: ranked[name][1] for name in names}}


def regime_report(spark):
    started = perf_counter()
    chosen = {name: candidates(SPLIT)[name] for name in STABILITY_MODELS}
    frame = (
        indexed_split(spark)
        .withColumn("_cell_hour", F.col("target_hour_ny"))
        .persist(StorageLevel.DISK_ONLY)
    )
    rows, _ = check_permutation(frame)
    attributes = date_attributes(frame)
    base, results = run_passes(frame, chosen, PASSES, permute, "exp042_regimes")
    frame.unpersist()
    by_regime = {}
    for regime, keep in regimes(attributes).items():
        base_dates = per_date(base, keep)
        if not base_dates:
            continue
        by_regime[regime] = {
            "dates": len(base_dates),
            "rows": int(sum(r["n"] for r in base_dates.values())),
            "base_mean_mae": mean_mae(base_dates, STABILITY_MODELS),
            "results": {
                label: importance_bootstrap(base_dates, per_date(cells, keep), STABILITY_MODELS)
                for label, cells in results.items()
            },
        }
    overall = _pass_results(base, results, STABILITY_MODELS)
    report = {
        "experiment": "EXP-042",
        "split": SPLIT,
        "rows": rows,
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "candidates": describe_candidates(chosen),
        "method": (
            "EXP-037 permutation (same row permutation) for six model columns; absolute errors "
            "kept per (date, hour) cell, so each regime's importance uses only its cells. "
            "Calendar regimes select whole dates; rush hours and nights select hours."
        ),
        "regime_definitions": {
            "federal_holiday": "days_until_next_holiday == 0",
            "school_or_summer_break": f"any of {list(ACTIVE_BREAKS)} == 0",
            "regular_weekday": "not weekend, holiday or break",
            "rush_hours": list(RUSH_HOURS),
            "night_0_5": "target_hour_ny <= 5",
        },
        "uncertainty": f"{BOOTSTRAP_REPS} paired bootstrap resamples of the regime's forecast dates, seed {SEED}",
        "rank_agreement": rank_agreement(overall, STABILITY_MODELS),
        "overall": overall,
        "regimes": by_regime,
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp042_regime_stability.json", report)
    return {"regimes": list(by_regime), "seconds": report["seconds"]}


# --- XGBoost native importance and TreeSHAP ---------------------------------------


def booster_names(booster):
    names = booster.feature_names
    return list(names) if names else [f"f{i}" for i in range(len(FEATURES))]


def load_boosters(source=MODELS):
    from xgboost.spark import SparkXGBRegressorModel

    return {
        t: SparkXGBRegressorModel.load(str(path)).get_booster()
        for t, path in xgboost_paths(source).items()
    }


def boosters_from_raw(raw):
    """Rebuild boosters from ``save_raw`` bytes inside a Spark Python worker, on the GPU."""
    import xgboost as xgb

    models = {}
    for t, model_bytes in raw.items():
        booster = xgb.Booster()
        booster.load_model(bytearray(model_bytes))
        booster.set_param({"device": "cuda"})
        models[t] = booster
    return models


def xgboost_importance(spark):
    started = perf_counter()
    boosters = load_boosters()
    native = {}
    for t, booster in boosters.items():
        names = dict(zip(booster_names(booster), FEATURES, strict=True))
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

        models = boosters_from_raw(shared.value)
        totals = np.zeros(len(fields))
        for batch in batches:
            x = batch[features].to_numpy(dtype=np.float32)
            matrix = xgb.DMatrix(x, missing=np.nan, feature_names=booster_names(models[TARGETS[0]]))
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
        "models": {t: str(p.relative_to(ROOT)) for t, p in xgboost_paths(MODELS).items()},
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
    parser.add_argument("stage", choices=("permutation", "xgboost", "conditional", "regimes"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    os.environ["PYTHONPATH"] = os.pathsep.join(
        filter(None, (str(ROOT / "src"), os.environ.get("PYTHONPATH")))
    )
    spark = session(threads=args.threads, gpu=True, python_daemon=False)
    stage = {
        "permutation": permutation,
        "xgboost": xgboost_importance,
        "conditional": conditional,
        "regimes": regime_report,
    }[args.stage]
    print(json.dumps(stage(spark), indent=2, default=str), flush=True)


if __name__ == "__main__":
    main()
