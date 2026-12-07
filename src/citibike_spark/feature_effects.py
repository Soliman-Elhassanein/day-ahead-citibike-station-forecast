"""Feature effects of the Spark-trained models on the validation split (EXP-040).

* ``ale``: first-order accumulated local effects (Apley & Zhu 2020) for every
  input. For a sample of validation rows, each row is moved to the lower and
  upper edge of its own bin of the feature, Spark scores both copies with the
  GPU scorer, and the mean difference per bin is accumulated and centred.
  Rows only move inside their own bin, so ALE avoids the impossible input
  combinations that partial dependence creates for correlated inputs.
* ``interactions``: XGBoost TreeSHAP interaction values (Lundberg et al.
  2020), computed in Spark ``mapInPandas`` with the boosters on the GPU, on a
  seeded sample of validation rows.

The test split is never read.
"""

import argparse
import json
import os
from functools import reduce
from time import perf_counter

import numpy as np
from pyspark import StorageLevel
from pyspark.sql import functions as F
from pyspark.sql import types as T

from .feature_importance import (
    KEYS,
    MODEL_NAMES,
    REPORTS,
    booster_names,
    boosters_from_raw,
    load_boosters,
    scoring_jobs,
)
from .model_grid import FEATURES, TARGETS
from .nn_eval import file_sha256
from .runtime import ROOT, bounded_rows, save_json, session
from .spark_gpu import (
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

SPLIT = "validation"
ALE_PER_MILLE = 100  # 10% of validation rows
INTERACTION_PER_MILLE = 100
MAX_DISTINCT_EDGES = 40
QUANTILE_BINS = 20


def sample(spark, per_mille):
    frame = _read(spark, DATASET / f"split={SPLIT}")
    return frame.where(F.pmod(F.xxhash64(*KEYS, F.lit(SEED)), F.lit(1000)) < per_mille)


def bin_edges(frame, feature):
    """Every observed value for a few distinct values, else unique quantiles."""
    observed = frame.where(~F.isnan(feature)).select(F.col(feature).cast("double").alias("v"))
    distinct = observed.distinct().limit(MAX_DISTINCT_EDGES + 1)
    values = sorted(r["v"] for r in bounded_rows(distinct, MAX_DISTINCT_EDGES + 1))
    if len(values) <= MAX_DISTINCT_EDGES:
        return values
    probabilities = list(np.linspace(0.0, 1.0, QUANTILE_BINS + 1))
    quantiles = observed.approxQuantile("v", probabilities, 1e-4)
    return sorted(set(float(q) for q in quantiles))


def bin_index(feature, edges):
    """1-based bin k covers (edges[k-1], edges[k]]; the minimum joins bin 1."""
    column = F.col(feature).cast("double")
    expr = F.when(column <= edges[1], F.lit(1))
    for k in range(2, len(edges) - 1):
        expr = expr.when(column <= edges[k], F.lit(k))
    return expr.otherwise(F.lit(len(edges) - 1))


def accumulate(edges, counts, diff_sums):
    """Centred ALE values at each edge from per-bin counts and difference sums."""
    counts = np.asarray(counts, dtype=np.float64)
    effects = np.divide(diff_sums, counts, out=np.zeros_like(counts), where=counts > 0)
    ale = np.concatenate(([0.0], np.cumsum(effects)))
    mids = (ale[:-1] + ale[1:]) / 2.0
    centre = float((mids * counts).sum() / counts.sum())
    return ale - centre


def ale(spark):
    started = perf_counter()
    chosen = {name: candidates(SPLIT)[name] for name in MODEL_NAMES}
    rows = sample(spark, ALE_PER_MILLE).persist(StorageLevel.DISK_ONLY)
    sampled = rows.count()
    edges = {f: bin_edges(rows, f) for f in FEATURES}
    parts = []
    for i, feature in enumerate(FEATURES):
        e = edges[feature]
        if len(e) < 2:
            continue
        array = F.array(*(F.lit(v) for v in e))
        base = (
            rows.where(~F.isnan(feature))
            .withColumn("_feature", F.lit(i))
            .withColumn("_bin", bin_index(feature, e))
        )
        for sign, offset in ((-1, 0), (1, 1)):
            value = F.element_at(array, F.col("_bin") + offset)
            parts.append(
                base.withColumn(feature, value.cast("float")).withColumn("_sign", F.lit(sign))
            )
    union = reduce(lambda a, b: a.unionByName(b), parts)
    merged = {}
    for job in scoring_jobs(chosen):
        exprs = [F.sum(F.when(F.col("_sign") == 1, 1).otherwise(0)).alias("n")]
        for name in job:
            for t in TARGETS:
                exprs.append(F.sum(F.col("_sign") * F.col(f"{name}.{t}")).alias(f"{name}__{t}"))
        scored = add_predictions(union, job)
        for r in bounded_rows(scored.groupBy("_feature", "_bin").agg(*exprs), 2000):
            merged.setdefault((r["_feature"], r["_bin"]), {}).update(r)
    cells = list(merged.values())
    rows.unpersist()

    curves = {}
    for i, feature in enumerate(FEATURES):
        e = edges[feature]
        bins = {r["_bin"]: r for r in cells if r["_feature"] == i}
        if len(e) < 2:
            curves[feature] = {"edges": e, "note": "single observed value; no effect"}
            continue
        counts = [bins.get(k, {}).get("n", 0) for k in range(1, len(e))]
        curve = {"edges": e, "bin_rows": counts, "ale": {}}
        for name in chosen:
            curve["ale"][name] = {}
            for t in TARGETS:
                diffs = [bins.get(k, {}).get(f"{name}__{t}", 0.0) or 0.0 for k in range(1, len(e))]
                values = accumulate(e, counts, diffs)
                curve["ale"][name][t] = {
                    "values": [float(v) for v in values],
                    "range": float(values.max() - values.min()),
                }
        curves[feature] = curve
    report = {
        "experiment": "EXP-040",
        "split": SPLIT,
        "sample": f"pmod(xxhash64(station_id, forecast_date_ny, target_hour_ny, 42), 1000) < {ALE_PER_MILLE}",
        "sampled_rows": sampled,
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "candidates": describe_candidates(chosen),
        "method": (
            "First-order ALE (Apley & Zhu 2020). Bins: every observed value when there are at "
            f"most {MAX_DISTINCT_EDGES}, else {QUANTILE_BINS} quantile bins. Rows with a missing "
            "value are left out of that feature's curve. Values are in predicted trips per "
            "station-hour, centred to a zero row-weighted mean."
        ),
        "curves": curves,
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp040_ale.json", report)
    return {"sampled_rows": sampled, "seconds": report["seconds"]}


def interactions(spark):
    started = perf_counter()
    boosters = load_boosters()
    raw = {t: bytes(b.save_raw("json")) for t, b in boosters.items()}
    shared = spark.sparkContext.broadcast(raw)
    features = list(FEATURES)
    d = len(features) + 1  # last row/column is the bias term

    def contributions(batches):
        import pandas as pd
        import xgboost as xgb

        models = boosters_from_raw(shared.value)
        names = booster_names(models[TARGETS[0]])
        rows = 0
        abs_sum = {t: np.zeros((d, d)) for t in TARGETS}
        signed_sum = {t: np.zeros((d, d)) for t in TARGETS}
        for batch in batches:
            x = batch[features].to_numpy(dtype=np.float32)
            matrix = xgb.DMatrix(x, missing=np.nan, feature_names=names)
            rows += len(x)
            for t in TARGETS:
                phi = models[t].predict(matrix, pred_interactions=True)
                abs_sum[t] += np.abs(phi).sum(axis=0)
                signed_sum[t] += phi.sum(axis=0)
        yield pd.DataFrame(
            [
                {
                    "rows": rows,
                    **{f"{t}__abs": abs_sum[t].ravel().tolist() for t in TARGETS},
                    **{f"{t}__sum": signed_sum[t].ravel().tolist() for t in TARGETS},
                }
            ]
        )

    fields = [T.StructField("rows", T.LongType())] + [
        T.StructField(f"{t}__{kind}", T.ArrayType(T.DoubleType()))
        for t in TARGETS
        for kind in ("abs", "sum")
    ]
    frame = sample(spark, INTERACTION_PER_MILLE).select(*features)
    parts = bounded_rows(frame.mapInPandas(contributions, T.StructType(fields)), 1000)
    rows = sum(p["rows"] for p in parts)
    result = {}
    for t in TARGETS:
        mean_abs = sum(np.array(p[f"{t}__abs"]) for p in parts).reshape(d, d) / rows
        mean = sum(np.array(p[f"{t}__sum"]) for p in parts).reshape(d, d) / rows
        pairs = []
        for i in range(len(features)):
            for j in range(i + 1, len(features)):
                # Phi_ij is split equally between (i, j) and (j, i); the pair total is twice it.
                pairs.append(
                    {
                        "pair": [features[i], features[j]],
                        "mean_abs": float(2 * mean_abs[i, j]),
                        "mean": float(2 * mean[i, j]),
                    }
                )
        pairs.sort(key=lambda p: -p["mean_abs"])
        main = {
            features[i]: {
                "main_effect_mean_abs": float(mean_abs[i, i]),
                "interaction_mean_abs": float(
                    2 * sum(mean_abs[i, j] for j in range(d - 1) if j != i)
                ),
            }
            for i in range(len(features))
        }
        result[t] = {"pairs": pairs, "per_feature": main}
    report = {
        "experiment": "EXP-040",
        "split": SPLIT,
        "rows": rows,
        "sample": f"pmod(xxhash64(station_id, forecast_date_ny, target_hour_ny, 42), 1000) < {INTERACTION_PER_MILLE}",
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "models": {t: str(p.relative_to(ROOT)) for t, p in xgboost_paths(MODELS).items()},
        "method": "XGBoost pred_interactions (TreeSHAP interaction values) on the GPU",
        "scale": "log-rate (margin) scale of the count:poisson boosters",
        "interactions": result,
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp040_xgboost_interactions.json", report)
    return {"rows": rows, "seconds": report["seconds"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stage", choices=("ale", "interactions"))
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    os.environ["PYTHONPATH"] = os.pathsep.join(
        filter(None, (str(ROOT / "src"), os.environ.get("PYTHONPATH")))
    )
    spark = session(threads=args.threads, gpu=True, python_daemon=False)
    stage = {"ale": ale, "interactions": interactions}[args.stage]
    print(json.dumps(stage(spark), indent=2, default=str), flush=True)


if __name__ == "__main__":
    main()
