"""Fit the shortlisted hourly count models on the entire labeled training split."""

import argparse
import hashlib
import json
from functools import partial
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
import pyarrow.parquet as pq
import torch
import xgboost as xgb
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from torch import nn

from .model_grid import FEATURES, HIDDEN_WIDTHS, HISTORY_MEANS, TARGETS, count_network, score
from .representations import LEARNING_RATE
from .runtime import save_json

SEED = 42
BATCH_SIZE = 8192
EPOCHS = 5
BOOST_ROUNDS = 100
READ_BATCH_SIZE = 262_144


def read_split(dataset, split, size):
    x = np.empty((size, len(FEATURES)), dtype=np.float32)
    y = np.empty((size, len(TARGETS)), dtype=np.float32)
    status = {"empty": "was_empty", "full": "was_full"} if split == "validation" else {}
    slices = {name: np.empty(size, dtype=bool) for name in status}
    fields = (*FEATURES, *TARGETS, *status.values())
    offset = 0
    for part in sorted((dataset / f"split={split}").glob("*.parquet")):
        for batch in pq.ParquetFile(part).iter_batches(batch_size=READ_BATCH_SIZE, columns=fields):
            batch_end = offset + len(batch)
            rows = slice(offset, batch_end)
            for i, name in enumerate(FEATURES):
                x[rows, i] = batch.column(name).to_numpy(zero_copy_only=False)
            for i, name in enumerate(TARGETS):
                y[rows, i] = batch.column(name).to_numpy(zero_copy_only=False)
            for name, field in status.items():
                slices[name][rows] = (
                    batch.column(field).fill_null(False).to_numpy(zero_copy_only=False)
                )
            offset = batch_end
    if offset != size or not np.isfinite(y).all() or (y < 0).any():
        raise ValueError(f"Invalid row count or targets in {split}: read {offset}, expected {size}")
    print(f"Loaded {offset:,} {split} rows", flush=True)
    return x, y, slices


def fit_xgboost(train, targets, validation, output):
    matrix = xgb.QuantileDMatrix(train, label=targets[:, 0], max_bin=256, nthread=8)
    print("Built full training quantile matrix", flush=True)
    predictions = []
    for i, target in enumerate(TARGETS):
        matrix.set_label(targets[:, i])
        booster = xgb.train(
            {
                "objective": "count:poisson",
                "tree_method": "hist",
                "device": "cuda",
                "max_depth": 6,
                "eta": 0.1,
                "seed": SEED,
                "nthread": 8,
                "max_bin": 256,
            },
            matrix,
            num_boost_round=BOOST_ROUNDS,
        )
        path = output / f"xgboost_{target}.ubj"
        booster.save_model(path)
        restored = xgb.Booster(model_file=path, params={"device": "cuda", "nthread": 8})
        # DMatrix supports native prediction for the saved CUDA booster.
        predictions.append(restored.predict(xgb.DMatrix(validation, nthread=8)))
        print(f"XGBoost {target}: {booster.num_boosted_rounds()} rounds", flush=True)
    return np.column_stack(predictions)


def fit_neural(train, targets, validation, output, hidden_widths, feature_names=FEATURES):
    if len(feature_names) != train.shape[1]:
        raise ValueError("Neural feature names do not match the input width")
    scaler = StandardScaler().fit(train)
    mean = torch.tensor(scaler.mean_, dtype=torch.float32, device="cuda")
    scale = torch.tensor(scaler.scale_, dtype=torch.float32, device="cuda")

    def normalized(values):
        return torch.as_tensor(values, device="cuda").sub_(mean).div_(scale).nan_to_num_()

    torch.manual_seed(SEED)
    model = count_network(train.shape[1], hidden_widths).to("cuda")
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)
    objective = nn.PoissonNLLLoss(log_input=False)
    inputs = normalized(train)
    labels = torch.as_tensor(targets, device="cuda")
    for epoch in range(EPOCHS):
        order = torch.randperm(len(inputs), device="cuda")
        total_loss = torch.zeros((), device="cuda")
        for idx in order.split(BATCH_SIZE):
            optimizer.zero_grad()
            loss = objective(model(inputs[idx]), labels[idx])
            loss.backward()
            optimizer.step()
            total_loss += loss.detach() * len(idx)
        print(
            f"Neural epoch {epoch + 1}/{EPOCHS}, loss {total_loss.item() / len(inputs):.5f}",
            flush=True,
        )
    path = output / "neural_network.pt"
    torch.save(
        {
            "model": model.state_dict(),
            "mean": mean,
            "scale": scale,
            "features": tuple(feature_names),
            "hidden_widths": tuple(hidden_widths),
        },
        path,
    )
    del inputs, labels, order, optimizer, model

    checkpoint = torch.load(path, map_location="cuda", weights_only=True)
    restored = count_network(len(checkpoint["features"]), checkpoint["hidden_widths"]).to("cuda")
    restored.load_state_dict(checkpoint["model"])
    restored.eval()
    mean, scale = checkpoint["mean"], checkpoint["scale"]
    with torch.inference_mode():
        return np.concatenate(
            [
                restored(normalized(validation[start : start + READ_BATCH_SIZE])).cpu().numpy()
                for start in range(0, len(validation), READ_BATCH_SIZE)
            ]
        )


def read_development(dataset):
    manifest_path = dataset / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if not manifest.get("known_targets_only"):
        raise ValueError("Use a dataset export with known targets only")
    counts = {row["split"]: row["rows"] for row in manifest["splits"]}
    train, y_train, _ = read_split(dataset, "train", counts["train"])
    validation, y_valid, slices = read_split(dataset, "validation", counts["validation"])
    history = validation[:, [FEATURES.index(name) for name in HISTORY_MEANS]]
    fallback = y_train.mean(axis=0, dtype=np.float64)
    baseline = score(y_valid, np.where(np.isnan(history), fallback, history), slices)
    print(f"History baseline MAE {baseline['all']['mean_mae']:.5f}", flush=True)
    return manifest_path, train, y_train, validation, y_valid, slices, baseline


def train_all(dataset, models, report_path, *, neural_only=False, hidden_widths=HIDDEN_WIDTHS):
    if models.exists() or report_path.exists():
        raise FileExistsError("Choose unused model and report destinations")
    if not torch.cuda.is_available():
        raise RuntimeError("The full training run requires CUDA")
    manifest_path, train, y_train, validation, y_valid, slices, baseline = read_development(dataset)

    models.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=f".{models.name}-", dir=models.parent) as folder:
        pending = Path(folder) / "models"
        pending.mkdir()
        fits = {}
        trainers = {"neural_network": partial(fit_neural, hidden_widths=hidden_widths)}
        if not neural_only:
            trainers["xgboost"] = fit_xgboost
        for name, fit in trainers.items():
            started = perf_counter()
            predictions = fit(train, y_train, validation, pending)
            fits[name] = {
                "validation": score(y_valid, predictions, slices, baseline=baseline),
                "fit_predict_seconds": round(perf_counter() - started, 3),
            }
            print(f"{name} MAE {fits[name]['validation']['all']['mean_mae']:.5f}", flush=True)
            torch.cuda.empty_cache()
        save_json(pending / "features.json", {"features": FEATURES, "targets": TARGETS})
        hashes = {}
        for artifact in sorted(pending.iterdir()):
            with artifact.open("rb") as file:
                hashes[artifact.name] = hashlib.file_digest(file, "sha256").hexdigest()
        pending.rename(models)
    save_json(
        report_path,
        {
            "dataset": str(dataset),
            "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
            "train_rows": len(train),
            "validation_rows": len(validation),
            "features": FEATURES,
            "seed": SEED,
            "neural_epochs": EPOCHS,
            "neural_batch_size": BATCH_SIZE,
            "neural_hidden_widths": hidden_widths,
            "xgboost_rounds_per_target": None if neural_only else BOOST_ROUNDS,
            "device": torch.cuda.get_device_name(),
            "versions": {
                package: version(package)
                for package in ("numpy", "pyarrow", "scikit-learn", "torch", "xgboost")
            },
            "history_baseline": baseline,
            "models": fits,
            "model_directory": str(models),
            "model_sha256": hashes,
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("models", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--neural-only", action="store_true")
    parser.add_argument("--hidden-widths", type=int, nargs="+", default=HIDDEN_WIDTHS)
    args = parser.parse_args()
    if min(args.hidden_widths) < 1:
        parser.error("Hidden layer widths must be positive")
    torch.set_num_threads(4)
    with threadpool_limits(limits=8):
        train_all(
            args.dataset,
            args.models,
            args.report,
            neural_only=args.neural_only,
            hidden_widths=args.hidden_widths,
        )


if __name__ == "__main__":
    main()
