"""Drop-group retraining importance (LOCO) on the Spark GPU path (EXP-039).

A group of inputs is removed by setting it to NaN in train and validation.
Every model maps an all-NaN input to one constant, so the retrained model
gets no information from the group. Importance is the validation MAE of the
retrained model minus that of a reference retrained with all inputs, with the
same seed and recipe (Lei et al. 2018; Williamson et al. 2023).

Stages:

* ``train-nn``: ``TorchDistributor`` retrains the Track B NB DCN-ResNet (the
  EXP-034 recipe) for every group and two seeds, plus two full references.
* ``train-xgb``: ``xgboost.spark`` (``device="cuda"``) retrains the EXP-035
  Poisson boosters for every group, plus a full reference.
* ``score``: Spark scores each setting on the GPU with the group blanked and
  writes the importance with date-clustered 95% intervals.

The test split is never read.
"""

import argparse
import json
import os
from time import perf_counter

from pyspark.sql import functions as F

from .feature_importance import CELLS, GROUPS, importance_bootstrap, mean_mae, per_date, score_cells
from .model_grid import FEATURES, TARGETS
from .nn_eval import file_sha256
from .nn_models import DISTANCE_COLS
from .runtime import ROOT, save_json, session
from .spark_gpu import (
    BASE_KWARGS,
    BOOTSTRAP_REPS,
    DATASET,
    MODELS,
    NN_TRAINING,
    SEED,
    XGB_PARAMS,
    _read,
    describe_candidates,
    gpu_train_worker,
    runtime_versions,
)

LOCO_MODELS = MODELS / "EXP-039-loco"
REPORTS = ROOT / "reports/modeling/feature_importance"
SEEDS = (42, 123)
DROP_GROUPS = {
    "is_weekend": ("is_weekend",),
    "days_since_previous": tuple(c for c in DISTANCE_COLS if "since_previous" in c),
    "history_variances": ("departures_variance_4w", "arrivals_variance_4w"),
    "hour": ("target_hour_ny",),
    "month": ("month",),
    "weekday_and_weekend": ("day_of_week", "is_weekend"),
    "all_calendar_distances": DISTANCE_COLS,
    "all_calendar": GROUPS["all_calendar"],
    "all_history": GROUPS["all_history"],
}
SETTINGS = {"full": (), **DROP_GROUPS}


def nn_spec(setting, seed):
    return {
        "exp_id": f"EXP-039-nb-{setting}-seed{seed}",
        "head_type": "nb",
        "loss": "nb",
        "seed": seed,
        "mask": list(SETTINGS[setting]),
    }


def nn_path(setting, seed):
    return LOCO_MODELS / nn_spec(setting, seed)["exp_id"] / "model.pt"


def xgb_paths(setting):
    return {t: LOCO_MODELS / f"EXP-039-xgb-{setting}" / t for t in TARGETS}


def blank(frame, columns):
    """Set ``columns`` to NaN, the representation every model reads as 'no value'."""
    for column in columns:
        frame = frame.withColumn(column, F.lit(float("nan")).cast("float"))
    return frame


def train_nn(spark):
    from pyspark.ml.torch.distributor import TorchDistributor

    manifest = json.loads((DATASET / "manifest.json").read_text())
    path = REPORTS / "exp039_loco_nn_training.json"
    previous = json.loads(path.read_text())["runs"] if path.exists() else []
    done = {run["exp_id"] for run in previous}
    specs = [
        nn_spec(setting, seed)
        for seed in SEEDS
        for setting in SETTINGS
        if nn_spec(setting, seed)["exp_id"] not in done
    ]
    config = {
        "features": manifest["features"],
        "stats": manifest["train_stats"],
        "rows": {row["split"]: row["rows"] for row in manifest["splits"]},
        "models_dir": str(LOCO_MODELS),
        "specs": specs,
    }
    started = perf_counter()
    output = (
        TorchDistributor(num_processes=1, local_mode=True, use_gpu=True).run(
            gpu_train_worker, config
        )
        if specs
        else {"runs": []}
    )
    report = {
        "experiment": "EXP-039",
        "launcher": "pyspark.ml.torch.distributor.TorchDistributor(num_processes=1, local_mode=True, use_gpu=True)",
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "model_type": "datesafe_twotower",
        "base_kwargs": {**BASE_KWARGS, "head_type": "nb"},
        "training": NN_TRAINING,
        "masking": "listed inputs set to NaN in train and validation tensors",
        "runs": previous + output["runs"],
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(path, report)
    return {"trained": len(output["runs"]), "seconds": report["seconds"]}


def train_xgb(spark):
    from xgboost.spark import SparkXGBRegressor

    train = _read(spark, DATASET / "split=train")
    path = REPORTS / "exp039_loco_xgboost_training.json"
    runs = json.loads(path.read_text())["runs"] if path.exists() else []
    for setting, columns in SETTINGS.items():
        frame = blank(train, columns)
        for t, model_path in xgb_paths(setting).items():
            if (model_path / "metadata").exists():
                continue
            started = perf_counter()
            model = SparkXGBRegressor(
                features_col=list(FEATURES),
                label_col=t,
                prediction_col=f"xgb_{t}",
                num_workers=1,
                missing=float("nan"),
                **XGB_PARAMS,
            ).fit(frame)
            model.write().overwrite().save(str(model_path))
            runs.append(
                {
                    "setting": setting,
                    "masked": list(columns),
                    "target": t,
                    "model_path": str(model_path.relative_to(ROOT)),
                    "rounds": model.get_booster().num_boosted_rounds(),
                    "fit_seconds": round(perf_counter() - started, 1),
                }
            )
            print(f"xgb {setting} {t}: {runs[-1]['fit_seconds']} s", flush=True)
            save_json(
                path,
                {
                    "experiment": "EXP-039",
                    "launcher": "xgboost.spark.SparkXGBRegressor(num_workers=1, device='cuda')",
                    "params": XGB_PARAMS,
                    "runs": runs,
                    "runtime": runtime_versions(spark),
                },
            )
    return {"runs": len(runs)}


def setting_candidates(setting):
    chosen = {f"nb_seed{seed}": ("nn", [nn_path(setting, seed)], "nb_median") for seed in SEEDS}
    chosen["xgboost"] = ("xgboost", xgb_paths(setting), None)
    return chosen


def with_seed_mean(cells):
    """Add the mean of the two NB seeds as its own column (``nb_seed_mean``)."""
    for row in cells.values():
        for t in TARGETS:
            row[f"nb_seed_mean__{t}__abs"] = sum(row[f"nb_seed{s}__{t}__abs"] for s in SEEDS) / len(
                SEEDS
            )
    return cells


def score(spark):
    started = perf_counter()
    # Cells are keyed by an unblanked copy of the hour, so blanking the hour keeps rows in place.
    frame = _read(spark, DATASET / "split=validation").withColumn(
        "_cell_hour", F.col("target_hour_ny")
    )
    names = [*(f"nb_seed{s}" for s in SEEDS), "nb_seed_mean", "xgboost"]
    cache = CELLS / "exp039_loco.json"
    stored = json.loads(cache.read_text()) if cache.exists() else {}
    cells = {}
    for setting, columns in SETTINGS.items():
        pass_started = perf_counter()
        if setting in stored:
            cells[setting] = {(d, int(h)): row for d, h, row in stored[setting]}
            continue
        chosen = setting_candidates(setting)
        cells[setting] = with_seed_mean(score_cells(blank(frame, columns), chosen))
        stored[setting] = [[d, h, row] for (d, h), row in cells[setting].items()]
        save_json(cache, stored)
        print(
            f"{setting}: {mean_mae(cells[setting], names)} ({perf_counter() - pass_started:.1f} s)",
            flush=True,
        )
    full = per_date(cells["full"])
    # Seed noise: the same full-input recipe retrained with the other seed.
    swapped = {
        day: {
            "n": row["n"],
            **{f"seed__{t}__abs": row[f"nb_seed{SEEDS[1]}__{t}__abs"] for t in TARGETS},
        }
        for day, row in full.items()
    }
    reference = {
        day: {
            "n": row["n"],
            **{f"seed__{t}__abs": row[f"nb_seed{SEEDS[0]}__{t}__abs"] for t in TARGETS},
        }
        for day, row in full.items()
    }
    report = {
        "experiment": "EXP-039",
        "split": "validation",
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "method": (
            "Leave-group-out retraining: inputs set to NaN in train and validation; importance = "
            "validation mean MAE of the retrained model minus the full-input reference with the "
            "same seed. nb_seed_mean averages the two NB seeds' absolute errors."
        ),
        "groups": {k: list(v) for k, v in DROP_GROUPS.items()},
        "candidates": {s: describe_candidates(setting_candidates(s)) for s in SETTINGS},
        "uncertainty": f"{BOOTSTRAP_REPS} paired bootstrap resamples of whole forecast dates, seed {SEED}",
        "mean_mae": {s: mean_mae(c, names) for s, c in cells.items()},
        "seed_noise": importance_bootstrap(reference, swapped, ["seed"])["seed"],
        "results": {
            setting: importance_bootstrap(full, per_date(cells[setting]), names)
            for setting in DROP_GROUPS
        },
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp039_loco_importance.json", report)
    return {"mean_mae": report["mean_mae"], "seconds": report["seconds"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stage", choices=("train-nn", "train-xgb", "score"))
    parser.add_argument("--threads", type=int, default=None)
    args = parser.parse_args()
    os.environ["PYTHONPATH"] = os.pathsep.join(
        filter(None, (str(ROOT / "src"), os.environ.get("PYTHONPATH")))
    )
    threads = args.threads or (4 if args.stage == "score" else 12)
    spark = session(threads=threads, gpu=True, python_daemon=False)
    stage = {"train-nn": train_nn, "train-xgb": train_xgb, "score": score}[args.stage]
    print(json.dumps(stage(spark), indent=2, default=str), flush=True)


if __name__ == "__main__":
    main()
