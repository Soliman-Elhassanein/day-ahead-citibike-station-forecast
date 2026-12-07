"""Spark big-data pipeline with GPU training.

Stages:

* ``prepare``: Spark builds dataset v006 (the v005 rows plus the New York
  forecast date as a grouping key, never a model input), computes the
  train-only normalization statistics, and writes shuffled Parquet shards.
* ``train-nn``: PySpark ``TorchDistributor`` (local mode, ``use_gpu=True``)
  launches the PyTorch training process on the GPU. The process streams the
  Spark-written shards batch by batch into GPU memory, so host memory holds
  one record batch at a time.
* ``train-xgb``: ``xgboost.spark`` trains Poisson boosters with
  ``device="cuda"``.
* ``score``: Spark scores a split with ``predict_batch_udf`` (models on the
  GPU), writes per-row predictions, and computes all metrics and the
  date-clustered bootstrap from Spark aggregates. The test split stays sealed
  unless a pre-registration file exists and ``--unseal-test`` is given.
"""

import argparse
import json
import os
import platform
import subprocess
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import numpy as np
from pyspark.sql import functions as F
from pyspark.sql import types as T

from .model_grid import FEATURES, HISTORY_MEANS, TARGETS
from .nn_eval import file_sha256
from .nn_models import DISTANCE_COLS, HISTORY_STAT_COLS
from .runtime import ROOT, bounded_rows, save_json, session

SOURCE = ROOT / "data/processed/training_data/v003"
REFERENCE = ROOT / "data/processed/training_data/v005"
DATASET = ROOT / "data/processed/training_data/v006"
MODELS = ROOT / "data/processed/models/v006-spark-gpu"
PRIOR_MODELS = ROOT / "data/processed/models/v005-nn-investigation"
PREDICTIONS = ROOT / "data/processed/predictions/v006"
REPORTS = ROOT / "reports/modeling/spark_gpu"
PREREGISTRATION = REPORTS / "test_preregistration.json"

SPLITS = ("train", "validation", "test")
SHARDS = {"train": 64, "validation": 16, "test": 16}
FLAGS = ("was_empty", "was_full")
SEED = 42
BOOTSTRAP_REPS = 2000
GPU_READ_BATCH = 262_144
PREDICT_BATCH = 65_536

BASE_KWARGS = {
    "arch": "dcn_resnet",
    "width": 128,
    "num_blocks": 3,
    "dropout": 0.10,
    "calendar_mode": "linear_5flag",
    "month_harmonics": 1,
}
# Same recipe as EXP-024/025/031 (branch3/branch4), now launched through Spark.
NN_SPECS = (
    *(
        {
            "exp_id": f"EXP-034-trackA-seed{seed}",
            "head_type": "poisson",
            "loss": "poisson",
            "seed": seed,
        }
        for seed in (42, 123, 777)
    ),
    {"exp_id": "EXP-034-nb-seed42", "head_type": "nb", "loss": "nb", "seed": 42},
)
NN_TRAINING = {
    "epochs": 5,
    "batch_size": 16384,
    "lr": 1e-3,
    "weight_decay": 1e-4,
    "calendar_weight_decay": 1e-1,
    "evals_per_epoch": 2,
}
XGB_PARAMS = {
    "objective": "count:poisson",
    "tree_method": "hist",
    "device": "cuda",
    "max_depth": 6,
    "learning_rate": 0.1,
    "n_estimators": 100,
    "max_bin": 256,
    "random_state": SEED,
}


def _read(spark, path):
    return spark.read.option("pathGlobFilter", "*.parquet").parquet(str(path))


def _num(name):
    """Numeric value rounded through float32 (as the NumPy path stores it); NaN becomes null."""
    value = F.col(name).cast("double")
    return F.when(value.isNull() | F.isnan(value), None).otherwise(
        value.cast("float").cast("double")
    )


def _pos(column):
    # Spark greatest() skips nulls; NumPy maximum keeps NaN. Keep missing as missing.
    return F.when(column.isNull(), None).otherwise(F.greatest(column, F.lit(0.0)))


def _f32(column):
    return column.cast("float").cast("double")


def _stat_columns(feature_names):
    """Spark twins of nn_models._station_continuous_cols and _extract_continuous_block."""
    dep_m, dep_v, arr_m, arr_v = (_pos(_num(name)) for name in HISTORY_STAT_COLS)
    station = [F.log1p(_pos(_num(name))) for name in HISTORY_STAT_COLS]
    station += [
        F.log1p(dep_m + arr_m),
        F.log1p(dep_m) - F.log1p(arr_m),
        F.log1p(dep_v / (dep_m + 1.0)),
        F.log1p(arr_v / (arr_m + 1.0)),
    ]
    known = {
        *HISTORY_STAT_COLS,
        *DISTANCE_COLS,
        "target_hour_ny",
        "day_of_week",
        "month",
        "is_weekend",
    }
    station += [_num(name) for name in feature_names if name not in known]
    distances = [F.log1p(_pos(_num(name))) for name in DISTANCE_COLS]
    continuous = [*station[:4], *distances, *station[4:]]
    return (
        [_num(name) for name in feature_names],
        [_f32(c) for c in continuous],
        [_f32(c) for c in station],
    )


def train_stats(train, feature_names=FEATURES):
    """Compute nn_models.fit_feature_stats from the Spark train split in one aggregation."""
    blocks = dict(zip(("raw", "cont", "station_cont"), _stat_columns(feature_names), strict=True))
    exprs = []
    for block, columns in blocks.items():
        for i, column in enumerate(columns):
            exprs += [
                F.avg(column).alias(f"{block}_m{i}"),
                F.stddev_pop(column).alias(f"{block}_s{i}"),
            ]
    exprs += [F.avg(F.col(t).cast("double")).alias(f"target_{t}") for t in TARGETS]
    row = train.agg(*exprs).first().asDict()
    stats = {}
    for block, columns in blocks.items():
        means = [row[f"{block}_m{i}"] for i in range(len(columns))]
        scales = [row[f"{block}_s{i}"] for i in range(len(columns))]
        stats[f"{block}_mean"] = [0.0 if m is None else float(m) for m in means]
        stats[f"{block}_scale"] = [
            1.0 if m is None or not s else float(s) for m, s in zip(means, scales, strict=True)
        ]
    stats["target_mean"] = [float(row[f"target_{t}"]) for t in TARGETS]
    return stats


def prepare(spark):
    """Build v006 in Spark: v005 rows plus the date key, float32 inputs, shuffled shards."""
    started = perf_counter()
    reference = json.loads((REFERENCE / "manifest.json").read_text())
    expected = {row["split"]: row for row in reference["splits"]}
    rows = _read(spark, SOURCE).where(
        F.col("departures").isNotNull() & F.col("arrivals").isNotNull()
    )
    stats = train_stats(rows.where(F.col("split") == "train"))
    nan = F.lit(float("nan")).cast("float")
    columns = [
        F.col("forecast_date_ny").cast("string").alias("forecast_date_ny"),
        "station_id",
        *(F.coalesce(_num(name).cast("float"), nan).alias(name) for name in FEATURES),
        *(F.col(t).cast("float").alias(t) for t in TARGETS),
        *(F.coalesce(F.col(flag), F.lit(False)).alias(flag) for flag in FLAGS),
    ]
    order = F.xxhash64("station_id", "forecast_date_ny", "target_hour_ny", F.lit(SEED))
    pending = DATASET.with_name(DATASET.name + ".pending")
    splits = []
    for split in SPLITS:
        (
            rows.where(F.col("split") == split)
            .select(*columns, order.alias("_order"))
            .repartition(SHARDS[split], "_order")
            .sortWithinPartitions("_order")
            .drop("_order")
            .write.mode("overwrite")
            .parquet(str(pending / f"split={split}"))
        )
        written = _read(spark, pending / f"split={split}")
        summary = (
            written.agg(
                F.count(F.lit(1)).alias("rows"),
                F.countDistinct("forecast_date_ny").alias("dates"),
                F.min("forecast_date_ny").alias("first_date"),
                F.max("forecast_date_ny").alias("last_date"),
                F.sum("departures").cast("long").alias("departures"),
                F.sum("arrivals").cast("long").alias("arrivals"),
            )
            .first()
            .asDict()
        )
        for key in ("rows", "dates", "first_date", "last_date", "departures", "arrivals"):
            if summary[key] != expected[split][key]:
                raise ValueError(f"{split} {key}: {summary[key]} != v005 {expected[split][key]}")
        splits.append({"split": split, "shards": SHARDS[split], **summary})
    manifest = {
        "purpose": "Spark GPU pipeline export: v005 rows plus forecast_date_ny as a grouping key",
        "source": str(SOURCE.relative_to(ROOT)),
        "source_manifest_sha256": file_sha256(SOURCE / "manifest.json"),
        "matches_manifest": str(REFERENCE.relative_to(ROOT)),
        "matches_manifest_sha256": file_sha256(REFERENCE / "manifest.json"),
        "features": list(FEATURES),
        "targets": list(TARGETS),
        "non_input_keys": ["forecast_date_ny", "station_id", *FLAGS],
        "missing_inputs": "float32 NaN",
        "shuffle": "rows hashed by xxhash64(station_id, forecast_date_ny, target_hour_ny, 42)",
        "splits": splits,
        "train_stats": stats,
        "runtime": runtime_versions(spark),
        "seconds": round(perf_counter() - started, 1),
    }
    save_json(pending / "manifest.json", manifest)
    if DATASET.exists():
        raise FileExistsError(f"{DATASET} already exists; remove it deliberately to rebuild")
    pending.rename(DATASET)
    return manifest


def runtime_versions(spark=None):
    info = {
        "python": platform.python_version(),
        "pyspark": version("pyspark"),
        "torch": version("torch"),
        "xgboost": version("xgboost"),
        "java_home": os.environ.get("JAVA_HOME"),
    }
    try:
        info["gpu"] = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        info["gpu"] = None
    if spark is not None:
        conf = spark.sparkContext.getConf()
        info["spark_master"] = conf.get("spark.master")
        info["spark_driver_memory"] = conf.get("spark.driver.memory")
        info["spark_driver_gpu"] = conf.get("spark.driver.resource.gpu.amount", "0")
    return info


def _load_split_to_gpu(split, rows, feature_names):
    """Stream Spark-written shards into GPU tensors; host memory holds one batch."""
    import pyarrow.parquet as pq
    import torch

    x = torch.empty((rows, len(feature_names)), dtype=torch.float32, device="cuda")
    y = torch.empty((rows, len(TARGETS)), dtype=torch.float32, device="cuda")
    offset = 0
    for part in sorted((DATASET / f"split={split}").glob("*.parquet")):
        reader = pq.ParquetFile(part)
        for batch in reader.iter_batches(
            batch_size=GPU_READ_BATCH, columns=[*feature_names, *TARGETS]
        ):
            end = offset + len(batch)
            host_x = np.column_stack(
                [batch.column(c).to_numpy(zero_copy_only=False) for c in feature_names]
            )
            host_y = np.column_stack(
                [batch.column(c).to_numpy(zero_copy_only=False) for c in TARGETS]
            )
            x[offset:end] = torch.from_numpy(host_x.astype(np.float32, copy=False))
            y[offset:end] = torch.from_numpy(host_y.astype(np.float32, copy=False))
            offset = end
    if offset != rows:
        raise ValueError(f"{split}: streamed {offset} rows, manifest says {rows}")
    return x, y


def gpu_train_worker(config):
    """Runs inside the TorchDistributor process: train each spec on the GPU."""
    import torch

    from .nn_models import l1_loss_fn, nb_loss_fn, poisson_loss_fn

    if not torch.cuda.is_available():
        raise RuntimeError("TorchDistributor process has no CUDA device")
    torch.set_float32_matmul_precision("high")
    losses = {
        "poisson": ("poisson_nll_log_link", poisson_loss_fn),
        "nb": ("negative_binomial_nll", nb_loss_fn),
        "l1": ("l1_direct", l1_loss_fn),
    }
    feature_names = tuple(config["features"])
    load_started = perf_counter()
    x_train, y_train = _load_split_to_gpu("train", config["rows"]["train"], feature_names)
    x_valid, y_valid = _load_split_to_gpu("validation", config["rows"]["validation"], feature_names)
    load_seconds = perf_counter() - load_started
    results = []
    index = {name: i for i, name in enumerate(feature_names)}
    for spec in config["specs"]:
        objective, loss_fn = losses[spec["loss"]]
        # Drop-column runs blank the listed inputs to NaN in train and validation,
        # which every model maps to one constant (no information), then restore them.
        masked = [index[name] for name in spec.get("mask", ())]
        saved = (x_train[:, masked].clone(), x_valid[:, masked].clone()) if masked else None
        if masked:
            x_train[:, masked] = float("nan")
            x_valid[:, masked] = float("nan")
        try:
            trained = _train_spec(
                spec, objective, loss_fn, feature_names, config, x_train, y_train, x_valid, y_valid
            )
        finally:
            if masked:
                x_train[:, masked], x_valid[:, masked] = saved
        path = trained.pop("checkpoint_path")
        results.append(
            {
                **spec,
                **trained,
                "objective": objective,
                "checkpoint": str(Path(path).relative_to(ROOT)),
                "model_sha256": file_sha256(path),
                "cuda_device": torch.cuda.get_device_name(),
                "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
                "peak_gpu_memory_gb": round(torch.cuda.max_memory_allocated() / 2**30, 3),
            }
        )
    return {"gpu_load_seconds": round(load_seconds, 1), "runs": results}


def _train_spec(
    spec, objective, loss_fn, feature_names, config, x_train, y_train, x_valid, y_valid
):
    from .nn_train import train_checkpoint

    return train_checkpoint(
        spec["exp_id"],
        "datesafe_twotower",
        {**BASE_KWARGS, "head_type": spec["head_type"]},
        loss_fn,
        objective,
        feature_names,
        config["stats"],
        x_train,
        y_train,
        x_valid,
        y_valid,
        Path(config["models_dir"]),
        seed=spec["seed"],
        device="cuda",
        **NN_TRAINING,
    )


def train_nn(spark):
    from pyspark.ml.torch.distributor import TorchDistributor

    manifest = json.loads((DATASET / "manifest.json").read_text())
    config = {
        "features": manifest["features"],
        "stats": manifest["train_stats"],
        "rows": {row["split"]: row["rows"] for row in manifest["splits"]},
        "models_dir": str(MODELS),
        "specs": list(NN_SPECS),
    }
    started = perf_counter()
    distributor = TorchDistributor(num_processes=1, local_mode=True, use_gpu=True)
    output = distributor.run(gpu_train_worker, config)
    report = {
        "experiment": "EXP-034",
        "launcher": "pyspark.ml.torch.distributor.TorchDistributor(num_processes=1, local_mode=True, use_gpu=True)",
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "model_type": "datesafe_twotower",
        "base_kwargs": BASE_KWARGS,
        "training": NN_TRAINING,
        **output,
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp034_torchdistributor_training.json", report)
    return report


def train_xgb(spark):
    from xgboost.spark import SparkXGBRegressor

    train = _read(spark, DATASET / "split=train")
    runs = []
    for target in TARGETS:
        started = perf_counter()
        estimator = SparkXGBRegressor(
            features_col=list(FEATURES),
            label_col=target,
            prediction_col=f"xgb_{target}",
            num_workers=1,
            missing=float("nan"),
            **XGB_PARAMS,
        )
        model = estimator.fit(train)
        path = MODELS / f"EXP-035-xgboost-{target}"
        model.write().overwrite().save(str(path))
        booster = model.get_booster()
        runs.append(
            {
                "target": target,
                "model_path": str(path.relative_to(ROOT)),
                "rounds": booster.num_boosted_rounds(),
                "booster_device": json.loads(booster.save_config())["learner"]["generic_param"].get(
                    "device"
                ),
                "fit_seconds": round(perf_counter() - started, 1),
            }
        )
    report = {
        "experiment": "EXP-035",
        "launcher": "xgboost.spark.SparkXGBRegressor(num_workers=1, device='cuda')",
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "params": XGB_PARAMS,
        "runs": runs,
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp035_xgboost_spark_training.json", report)
    return report


def _nn_udf(nn_candidates):
    """One GPU UDF for every network candidate, so each Spark task holds one CUDA context.

    ``nn_candidates`` maps name -> (checkpoint paths, decode). The result struct
    has one ``<name>__<target>`` field per candidate and target.
    """
    from pyspark.ml.functions import predict_batch_udf

    specs = {
        name: ([str(p) for p in paths], decode) for name, (paths, decode) in nn_candidates.items()
    }
    features = tuple(FEATURES)
    fields = [f"{name}__{t}" for name in specs for t in TARGETS]

    def make_predict_fn():
        import torch

        models = load_networks(specs, features)

        def predict(inputs):
            x = torch.as_tensor(inputs.astype(np.float32, copy=False), device="cuda")
            result = {}
            for name, out in network_outputs(models, specs, x).items():
                out = out.to(torch.float64).cpu().numpy()
                for i, t in enumerate(TARGETS):
                    result[f"{name}__{t}"] = out[:, i]
            return result

        return predict

    return predict_batch_udf(
        make_predict_fn,
        return_type=T.StructType([T.StructField(f, T.DoubleType(), True) for f in fields]),
        batch_size=PREDICT_BATCH,
        input_tensor_shapes=[[len(FEATURES)]],
    )


def load_networks(specs, features=tuple(FEATURES)):
    """Load every checkpoint named in ``specs`` (name -> (paths, decode)) onto the GPU."""
    import torch

    from .nn_models import build_model

    torch.set_float32_matmul_precision("high")
    models = {}
    for path in sorted({str(p) for paths, _ in specs.values() for p in paths}):
        ckpt = torch.load(path, map_location="cuda", weights_only=True)
        if tuple(ckpt["feature_names"]) != tuple(features):
            raise ValueError(f"{path} was trained on different features")
        model = build_model(ckpt["model_type"], features, ckpt["stats"], ckpt["model_kwargs"]).to(
            "cuda"
        )
        model.load_state_dict(ckpt["model"])
        models[path] = model.eval()
    return models


def network_outputs(models, specs, x):
    """Decoded predictions (rows x targets) for each named network candidate."""
    import torch

    from .nn_eval import nb_exact_median, poisson_exact_median

    out = {}
    with torch.inference_mode():
        means = {path: model.predict_mean(x) for path, model in models.items()}
        for name, (paths, decode) in specs.items():
            paths = [str(p) for p in paths]
            if decode == "nb_median":
                log_mu, r = models[paths[0]](x)
                out[name] = nb_exact_median(torch.exp(log_mu), r)
            else:
                value = torch.stack([means[p] for p in paths]).mean(dim=0)
                out[name] = poisson_exact_median(value) if decode == "poisson_median" else value
    return out


def xgboost_paths(source):
    """Target -> saved SparkXGBRegressorModel path: a directory of EXP-035 models or a dict."""
    if isinstance(source, dict):
        return {t: Path(source[t]) for t in TARGETS}
    return {t: Path(source) / f"EXP-035-xgboost-{t}" for t in TARGETS}


def candidates(split):
    """Prediction columns to score: name -> (kind, source, decode)."""
    spark_a = [MODELS / f"EXP-034-trackA-seed{s}/model.pt" for s in (42, 123, 777)]
    spark_nb = [MODELS / "EXP-034-nb-seed42/model.pt"]
    chosen = {
        "four_week": ("baseline", None, None),
        "xgboost_spark_gpu": ("xgboost", MODELS, None),
        "spark_trackA_ensemble": ("nn", spark_a, "mean"),
        "spark_trackB_nb_median": ("nn", spark_nb, "nb_median"),
    }
    if split == "test":
        return chosen
    prior_a = [
        PRIOR_MODELS / name / "model.pt"
        for name in ("EXP-024", "EXP-031-trackA-seed123", "EXP-031-trackA-seed777")
    ]
    return {
        **chosen,
        **{
            f"spark_trackA_seed{s}": ("nn", [p], "mean")
            for s, p in zip((42, 123, 777), spark_a, strict=True)
        },
        "spark_trackA_ensemble_poisson_median": ("nn", spark_a, "poisson_median"),
        "spark_nb_mean": ("nn", spark_nb, "mean"),
        "prior_EXP031_trackA_ensemble": ("nn", prior_a, "mean"),
        "prior_EXP025_nb_median": ("nn", [PRIOR_MODELS / "EXP-025/model.pt"], "nb_median"),
    }


def _groups():
    hour = F.col("target_hour_ny")
    return {
        "all": F.lit(True),
        "empty": F.col("was_empty"),
        "full": F.col("was_full"),
        "history_nan": F.isnan("departures_mean_4w"),
        "history_zero": F.col("departures_mean_4w") == 0,
        "var_nan": F.isnan("departures_variance_4w"),
        "holiday": F.col("days_until_next_holiday") == 0,
        "night_0_5": hour.between(0, 5),
        "rush_hr": hour.between(7, 9) | hour.between(17, 19),
    }


def _metrics(row, names, groups):
    out = {}
    for name in names:
        out[name] = {}
        for group in groups:
            n = row[f"{group}__n"]
            if not n:
                out[name][group] = {"rows": 0}
                continue
            entry = {"rows": int(n)}
            for t in TARGETS:
                key = f"{name}__{group}__{t}"
                entry[t] = {
                    "mae": row[f"{key}__abs"] / n,
                    "rmse": float(np.sqrt(row[f"{key}__sq"] / n)),
                    "bias": row[f"{key}__err"] / n,
                }
            for stat in ("mae", "rmse", "bias"):
                entry[f"mean_{stat}"] = float(np.mean([entry[t][stat] for t in TARGETS]))
            out[name][group] = entry
        for group, entry in out[name].items():
            if entry["rows"]:
                entry["mae_delta_vs_four_week"] = (
                    entry["mean_mae"] - out["four_week"][group]["mean_mae"]
                )
    return out


def date_bootstrap(per_date, names, reps=BOOTSTRAP_REPS, seed=SEED):
    """Resample whole forecast dates (clusters) with replacement; 95% percentile intervals."""
    n = np.array([r["n"] for r in per_date], dtype=np.float64)
    draws = np.random.default_rng(seed).integers(0, len(n), size=(reps, len(n)))
    rows = n[draws].sum(axis=1)

    def arr(name, stat, t):
        return np.array([r[f"{name}__{t}__{stat}"] for r in per_date], dtype=np.float64)

    abs_sum = {name: sum(arr(name, "abs", t) for t in TARGETS) for name in names}

    def interval(values):
        low, high = np.percentile(values, [2.5, 97.5])
        return {"low": float(low), "high": float(high)}

    out = {"dates": len(n), "reps": reps, "seed": seed, "estimates": {}, "paired_mae_deltas": {}}
    for name in names:
        mae = abs_sum[name][draws].sum(axis=1) / (len(TARGETS) * rows)
        rmse = np.mean(
            [np.sqrt(arr(name, "sq", t)[draws].sum(axis=1) / rows) for t in TARGETS], axis=0
        )
        bias = sum(arr(name, "err", t)[draws].sum(axis=1) for t in TARGETS) / (len(TARGETS) * rows)
        out["estimates"][name] = {
            "mean_mae_ci95": interval(mae),
            "mean_rmse_ci95": interval(rmse),
            "mean_bias_ci95": interval(bias),
            "mean_mae_se": float(mae.std(ddof=1)),
        }
    references = [
        r for r in ("four_week", "xgboost_spark_gpu", "spark_trackA_ensemble") if r in names
    ]
    for reference in references:
        for name in names:
            if name == reference:
                continue
            delta = (abs_sum[name] - abs_sum[reference])[draws].sum(axis=1) / (len(TARGETS) * rows)
            out["paired_mae_deltas"][f"{name} - {reference}"] = {
                **interval(delta),
                "share_below_zero": float((delta < 0).mean()),
            }
    return out


def score(spark, split, unseal_test=False):
    if split == "test":
        if not unseal_test or not PREREGISTRATION.exists():
            raise PermissionError("Test split is sealed: pre-register and pass --unseal-test")
        registered = json.loads(PREREGISTRATION.read_text())["candidates"]
        if sorted(registered) != sorted(candidates("test")):
            raise ValueError("Test candidates differ from the pre-registration")
    started = perf_counter()
    chosen = candidates(split)
    frame = add_predictions(_read(spark, DATASET / f"split={split}"), chosen)
    keep = [
        "forecast_date_ny",
        "station_id",
        "target_hour_ny",
        *TARGETS,
        *FLAGS,
        "departures_mean_4w",
        "departures_variance_4w",
        "days_until_next_holiday",
        *chosen,
    ]
    output = PREDICTIONS / f"split={split}"
    frame.select(*keep).write.mode("overwrite").parquet(str(output))
    scored = _read(spark, output)

    groups = _groups()
    names = list(chosen)
    exprs = []
    for group, condition in groups.items():
        exprs.append(F.sum(F.when(condition, 1).otherwise(0)).alias(f"{group}__n"))
        for name in names:
            for t in TARGETS:
                err = F.col(f"{name}.{t}") - F.col(t)
                key = f"{name}__{group}__{t}"
                exprs += [
                    F.sum(F.when(condition, F.abs(err))).alias(f"{key}__abs"),
                    F.sum(F.when(condition, err * err)).alias(f"{key}__sq"),
                    F.sum(F.when(condition, err)).alias(f"{key}__err"),
                ]
    totals = scored.agg(*exprs).first().asDict()
    invalid = scored.where(
        F.greatest(
            *(F.isnan(F.col(f"{n}.{t}")) | (F.col(f"{n}.{t}") < 0) for n in names for t in TARGETS)
        )
    ).count()
    if invalid:
        raise ValueError(f"{invalid} rows have NaN or negative predictions")

    date_exprs = [F.count(F.lit(1)).alias("n")]
    for name in names:
        for t in TARGETS:
            err = F.col(f"{name}.{t}") - F.col(t)
            date_exprs += [
                F.sum(F.abs(err)).alias(f"{name}__{t}__abs"),
                F.sum(err * err).alias(f"{name}__{t}__sq"),
                F.sum(err).alias(f"{name}__{t}__err"),
            ]
    per_date = bounded_rows(
        scored.groupBy("forecast_date_ny").agg(*date_exprs).orderBy("forecast_date_ny"), 1000
    )
    report = {
        "split": split,
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "predictions": str(output.relative_to(ROOT)),
        "rows": int(totals["all__n"]),
        "candidates": describe_candidates(chosen),
        "scorer": "Spark predict_batch_udf (CUDA) + Spark aggregation",
        "metrics": _metrics(totals, names, groups),
        "date_clustered_bootstrap": date_bootstrap(per_date, names),
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / f"score_{split}.json", report)
    save_json(REPORTS / f"score_{split}_per_date.json", per_date)
    return report


def describe_candidates(chosen):
    return {
        name: {
            "kind": kind,
            "decode": decode,
            "sources": None
            if source is None
            else {t: str(Path(p).relative_to(ROOT)) for t, p in source.items()}
            if isinstance(source, dict)
            else (
                [str(Path(p).relative_to(ROOT)) for p in source]
                if isinstance(source, list)
                else str(Path(source).relative_to(ROOT))
            ),
            "sha256": [file_sha256(p) for p in source] if isinstance(source, list) else None,
        }
        for name, (kind, source, decode) in chosen.items()
    }


def add_predictions(frame, chosen):
    """Add one struct column per candidate with a prediction for each target."""
    fallback = json.loads((DATASET / "manifest.json").read_text())["train_stats"]["target_mean"]
    for name, (kind, source, _decode) in chosen.items():
        if kind == "baseline":
            frame = frame.withColumn(
                name,
                F.struct(
                    *(
                        F.when(F.isnan(h), F.lit(fallback[i]))
                        .otherwise(F.col(h).cast("double"))
                        .alias(t)
                        for i, (t, h) in enumerate(zip(TARGETS, HISTORY_MEANS, strict=True))
                    )
                ),
            )
        elif kind == "xgboost":
            from xgboost.spark import SparkXGBRegressorModel

            for path in xgboost_paths(source).values():
                frame = SparkXGBRegressorModel.load(str(path)).transform(frame)
            frame = frame.withColumn(
                name, F.struct(*(F.col(f"xgb_{t}").cast("double").alias(t) for t in TARGETS))
            ).drop(*(f"xgb_{t}" for t in TARGETS))
    networks = {name: (src, dec) for name, (kind, src, dec) in chosen.items() if kind == "nn"}
    if not networks:
        return frame
    frame = frame.withColumn("_nn", _nn_udf(networks)(F.array(*FEATURES)))
    for name in networks:
        frame = frame.withColumn(
            name, F.struct(*(F.col(f"_nn.{name}__{t}").alias(t) for t in TARGETS))
        )
    return frame.drop("_nn")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stage", choices=("prepare", "train-nn", "train-xgb", "score"))
    parser.add_argument("--split", choices=("validation", "test"), default="validation")
    parser.add_argument("--unseal-test", action="store_true")
    parser.add_argument("--threads", type=int, default=None)
    args = parser.parse_args()
    # TorchDistributor re-imports this package in a fresh torchrun process.
    os.environ["PYTHONPATH"] = os.pathsep.join(
        filter(None, (str(ROOT / "src"), os.environ.get("PYTHONPATH")))
    )
    # Scoring keeps few concurrent Python workers so each holds one CUDA context.
    threads = args.threads or (4 if args.stage == "score" else 12)
    spark = session(threads=threads, gpu=args.stage != "prepare")
    stage = {
        "prepare": lambda: prepare(spark),
        "train-nn": lambda: train_nn(spark),
        "train-xgb": lambda: train_xgb(spark),
        "score": lambda: score(spark, args.split, args.unseal_test),
    }[args.stage]
    result = stage()
    print(json.dumps(result, indent=2, default=str)[:4000])


if __name__ == "__main__":
    main()
