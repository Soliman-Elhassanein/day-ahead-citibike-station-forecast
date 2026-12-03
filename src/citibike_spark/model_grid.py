"""Compare six feature representations and three predictors on development splits."""

import argparse
import hashlib
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import duckdb
import numpy as np
import torch
import xgboost as xgb
from sklearn.impute import SimpleImputer
from sklearn.linear_model import PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from torch import nn

from .representations import REDUCTIONS, represent, train_batches
from .runtime import save_json

TARGETS = ("departures", "arrivals")
HISTORY_MEANS = tuple(f"{target}_mean_4w" for target in TARGETS)
FEATURES = (
    "target_hour_ny",
    "day_of_week",
    "is_weekend",
    "month",
    "days_since_previous_holiday",
    "days_until_next_holiday",
    "days_until_next_summer_break",
    *(
        f"days_{direction}_{size}_break"
        for size in ("small", "medium", "large")
        for direction in ("since_previous", "until_next")
    ),
    *(f"{target}_{stat}_4w" for target in TARGETS for stat in ("mean", "variance")),
)
MODELS = ("poisson", "xgboost", "neural_network")
HIDDEN_WIDTHS = (64, 32)


def load_sample(db, dataset, split, size, seed):
    # One reader and a sorted file list make the reservoir sample repeatable.
    files = sorted(str(path) for path in (dataset / f"split={split}").glob("*.parquet"))
    table = db.sql(
        f"""
        select {", ".join((*FEATURES, *TARGETS))},
               was_empty is true as empty, was_full is true as full
        from (select * from read_parquet(?) where departures is not null and arrivals is not null)
        using sample {size} rows (reservoir, {seed})
        """,
        params=[files],
    ).to_arrow_table()
    if len(table) != size:
        raise ValueError(f"{split} contains {len(table)} eligible rows, fewer than {size}")
    x, y = (
        np.column_stack([table[name].to_numpy() for name in columns]).astype(np.float32)
        for columns in (FEATURES, TARGETS)
    )
    slices = {name: table[name].to_numpy() for name in ("empty", "full")}
    return x, y, slices


def count_network(width, hidden_widths=HIDDEN_WIDTHS):
    layers = []
    for hidden_width in hidden_widths:
        layers.extend((nn.Linear(width, hidden_width), nn.ReLU()))
        width = hidden_width
    return nn.Sequential(*layers, nn.Linear(width, len(TARGETS)), nn.Softplus())


def predict(model, train, targets, validation, epochs, seed, device):
    if model == "neural_network":
        torch.manual_seed(seed)
        network = count_network(train.shape[1]).to(device)
        objective = nn.PoissonNLLLoss(log_input=False)
        inputs, outputs = (torch.as_tensor(values, device=device) for values in (train, targets))
        train_batches(network, (inputs, outputs), lambda x, y: objective(network(x), y), epochs)
        with torch.inference_mode():
            return network(torch.as_tensor(validation, device=device)).cpu().numpy()

    if model == "poisson":
        return np.column_stack(
            [
                PoissonRegressor(alpha=0.01, max_iter=300).fit(train, y).predict(validation)
                for y in targets.T
            ]
        )

    results = []
    valid_matrix = xgb.DMatrix(validation, nthread=4)
    for y in targets.T:
        train_matrix = xgb.DMatrix(train, label=y, nthread=4)
        booster = xgb.train(
            {
                "objective": "count:poisson",
                "tree_method": "hist",
                "device": device,
                "max_depth": 6,
                "eta": 0.1,
                "seed": seed,
                "nthread": 4,
            },
            train_matrix,
            num_boost_round=100,
        )
        results.append(booster.predict(valid_matrix))
    return np.column_stack(results)


def score(targets, predictions, slices):
    if predictions.shape != targets.shape or not np.isfinite(predictions).all():
        raise ValueError("Predictions must contain one finite count per target and row")
    if (predictions < 0).any():
        raise ValueError("Count predictions must be nonnegative")
    errors = predictions.astype(np.float64) - targets
    scores = {}
    for name, mask in {"all": slice(None), **slices}.items():
        subset = errors[mask]
        if len(subset) == 0:
            scores[name] = {"rows": 0}
            continue
        mae = np.abs(subset).mean(axis=0)
        rmse = np.sqrt(np.square(subset).mean(axis=0))
        scores[name] = {
            "rows": len(subset),
            "mean_mae": float(mae.mean()),
            **{
                target: {"mae": float(m), "rmse": float(r)}
                for target, m, r in zip(TARGETS, mae, rmse, strict=True)
            },
        }
    return scores


def run(args):
    device = "cuda" if args.device == "auto" and torch.cuda.is_available() else args.device
    if device == "auto":
        device = "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but PyTorch could not find a CUDA device")
    torch.set_num_threads(4)
    with duckdb.connect(config={"threads": 1}) as db:
        x_train, y_train, _ = load_sample(db, args.dataset, "train", args.train_rows, args.seed)
        x_valid, y_valid, slices = load_sample(
            db, args.dataset, "validation", args.validation_rows, args.seed
        )

    history = x_valid[:, [FEATURES.index(name) for name in HISTORY_MEANS]]
    baseline = np.where(np.isnan(history), y_train.mean(axis=0), history)
    preprocessor = make_pipeline(
        SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler()
    )
    train = preprocessor.fit_transform(x_train)
    validation = preprocessor.transform(x_valid)

    entries = []
    for reduction in REDUCTIONS:
        started = perf_counter()
        reduced_train, reduced_valid = represent(
            train, validation, reduction, args.latent, args.epochs, args.seed, device
        )
        if reduction != "none":
            scaler = StandardScaler().fit(reduced_train)
            reduced_train = scaler.transform(reduced_train)
            reduced_valid = scaler.transform(reduced_valid)
        reduction_seconds = perf_counter() - started
        for model in MODELS:
            started = perf_counter()
            predictions = predict(
                model, reduced_train, y_train, reduced_valid, args.epochs, args.seed, device
            )
            metrics = score(y_valid, predictions, slices)
            entries.append(
                {
                    "reduction": reduction,
                    "model": model,
                    "features": reduced_train.shape[1],
                    "reduction_seconds": round(reduction_seconds, 3),
                    "fit_predict_seconds": round(perf_counter() - started, 3),
                    "validation": metrics,
                }
            )
            print(f"{reduction:>4} {model:>14}   MAE {metrics['all']['mean_mae']:.4f}", flush=True)
    return {
        "dataset": str(args.dataset),
        "manifest_sha256": hashlib.sha256(
            (args.dataset / "manifest.json").read_bytes()
        ).hexdigest(),
        "seed": args.seed,
        "latent": args.latent,
        "epochs": args.epochs,
        "device": device,
        "gpu": torch.cuda.get_device_name() if device == "cuda" else None,
        "train_rows": len(train),
        "validation_rows": len(validation),
        "sample_sha256": {
            split: hashlib.sha256(x.tobytes() + y.tobytes()).hexdigest()
            for split, x, y in (("train", x_train, y_train), ("validation", x_valid, y_valid))
        },
        "features": list(FEATURES),
        "versions": {
            package: version(package)
            for package in ("duckdb", "numpy", "scikit-learn", "torch", "xgboost")
        },
        "history_baseline": score(y_valid, baseline, slices),
        "experiments": entries,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--train-rows", type=int, default=100_000)
    parser.add_argument("--validation-rows", type=int, default=30_000)
    parser.add_argument("--latent", type=int, default=8)
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    if not 0 < args.latent < len(FEATURES) or args.latent > args.train_rows:
        parser.error(
            "Latent size must be smaller than the input width and at most the train sample size"
        )
    if min(args.epochs, args.train_rows, args.validation_rows) < 1 or args.seed < 0:
        parser.error("Epochs and sample sizes must be positive and the seed must be nonnegative")
    with threadpool_limits(limits=4):
        result = run(args)
    save_json(args.output, result)


if __name__ == "__main__":
    main()
