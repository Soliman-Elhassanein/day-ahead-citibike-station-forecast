"""Train full-data reduced-feature models against the four-week history baseline."""

import argparse
import hashlib
import json
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
import torch
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .full_training import (
    BATCH_SIZE,
    BOOST_ROUNDS,
    EPOCHS,
    READ_BATCH_SIZE,
    SEED,
    fit_neural,
    fit_xgboost,
    read_development,
)
from .model_grid import FEATURES, HIDDEN_WIDTHS, TARGETS, score
from .representations import REDUCTIONS, Autoencoder, train_batches
from .runtime import save_json

LATENT = 8
LATENT_FEATURES = tuple(f"component_{i}" for i in range(1, LATENT + 1))
DEEP_WIDTHS = (64, 64, 64)
REDUCED_METHODS = tuple(name for name in REDUCTIONS if name != "none")


def latent_features(train, validation, reduction, output):
    if reduction == "pca":
        pca = PCA(n_components=LATENT, svd_solver="covariance_eigh").fit(train)
        np.savez(output / "pca.npz", mean=pca.mean_, components=pca.components_)
        return pca.transform(train), pca.transform(validation)

    torch.manual_seed(SEED)
    model = Autoencoder(len(FEATURES), LATENT, reduction).to("cuda")
    inputs = torch.as_tensor(train, device="cuda")
    train_batches(model, (inputs,), model.loss, EPOCHS, batch_size=BATCH_SIZE)
    torch.save(model.state_dict(), output / "autoencoder.pt")
    del inputs
    encoded = []
    with torch.inference_mode():
        for values in (train, validation):
            result = np.empty((len(values), LATENT), dtype=np.float32)
            for start in range(0, len(values), READ_BATCH_SIZE):
                end = min(start + READ_BATCH_SIZE, len(values))
                result[start:end] = (
                    model.encode(torch.as_tensor(values[start:end], device="cuda")).cpu().numpy()
                )
            encoded.append(result)
    return tuple(encoded)


def run_reduction(
    train, y_train, validation, y_valid, slices, baseline, reduction, folder, configuration
):
    destination = folder / reduction
    if destination.exists():
        completed = json.loads((destination / "metrics.json").read_text())
        if completed["configuration"] != configuration:
            raise ValueError(f"Existing results for {reduction} use a different configuration")
        for name, digest in completed["sha256"].items():
            with (destination / name).open("rb") as artifact:
                if hashlib.file_digest(artifact, "sha256").hexdigest() != digest:
                    raise ValueError(f"Existing checkpoint changed: {destination / name}")
        print(f"Verified completed {reduction} run", flush=True)
        return completed

    print(f"Starting {reduction}", flush=True)
    with TemporaryDirectory(prefix=f".{reduction}-", dir=folder) as stage:
        pending = Path(stage) / "result"
        pending.mkdir()
        started = perf_counter()
        x_train, x_valid = latent_features(train, validation, reduction, pending)
        scaler = StandardScaler(copy=False).fit(x_train)
        np.savez(pending / "latent_scaler.npz", mean=scaler.mean_, scale=scaler.scale_)
        x_train, x_valid = scaler.transform(x_train), scaler.transform(x_valid)
        torch.cuda.empty_cache()
        encoding_seconds = perf_counter() - started
        trainers = {
            "xgboost": fit_xgboost,
            "neural_64_32": partial(
                fit_neural, hidden_widths=HIDDEN_WIDTHS, feature_names=LATENT_FEATURES
            ),
            "neural_64_64_64": partial(
                fit_neural, hidden_widths=DEEP_WIDTHS, feature_names=LATENT_FEATURES
            ),
        }
        fits = {}
        for name, fit in trainers.items():
            model_path = pending / name
            model_path.mkdir()
            started = perf_counter()
            predictions = fit(x_train, y_train, x_valid, model_path)
            metrics = score(y_valid, predictions, slices, baseline=baseline)
            fits[name] = {
                "validation": metrics,
                "fit_predict_seconds": round(perf_counter() - started, 3),
            }
            print(f"{reduction} {name}: MAE {metrics['all']['mean_mae']:.5f}", flush=True)
            del predictions
            torch.cuda.empty_cache()
        hashes = {}
        for path in sorted(pending.rglob("*")):
            if path.is_file():
                with path.open("rb") as artifact:
                    hashes[str(path.relative_to(pending))] = hashlib.file_digest(
                        artifact, "sha256"
                    ).hexdigest()
        completed = {
            "configuration": configuration,
            "reduction": reduction,
            "encoding_seconds": round(encoding_seconds, 3),
            "models": fits,
            "sha256": hashes,
        }
        save_json(pending / "metrics.json", completed)
        pending.rename(destination)
    return completed


def train_grid(dataset, folder, report, reductions):
    if report.exists():
        raise FileExistsError(report)
    if not torch.cuda.is_available():
        raise RuntimeError("The full grid requires CUDA")
    manifest_path, train, y_train, validation, y_valid, slices, baseline = read_development(dataset)
    configuration = {
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "features": list(FEATURES),
        "targets": list(TARGETS),
        "seed": SEED,
        "latent_width": LATENT,
        "epochs": EPOCHS,
        "batch_size": BATCH_SIZE,
        "xgboost_rounds": BOOST_ROUNDS,
        "baseline": "four_week_history",
        "neural_hidden_widths": [list(HIDDEN_WIDTHS), list(DEEP_WIDTHS)],
    }
    folder.mkdir(parents=True, exist_ok=True)
    scaler = StandardScaler(copy=False).fit(train)
    np.savez(folder / "input_scaler.npz", mean=scaler.mean_, scale=scaler.scale_)
    train = np.nan_to_num(scaler.transform(train), copy=False)
    validation = np.nan_to_num(scaler.transform(validation), copy=False)
    results = [
        run_reduction(
            train, y_train, validation, y_valid, slices, baseline, name, folder, configuration
        )
        for name in reductions
    ]
    save_json(
        report,
        {
            **configuration,
            "dataset": str(dataset),
            "train_rows": len(train),
            "validation_rows": len(validation),
            "gpu": torch.cuda.get_device_name(),
            "history_baseline": baseline,
            "model_directory": str(folder),
            "reductions": results,
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("models", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--reductions", nargs="+", choices=REDUCED_METHODS, default=REDUCED_METHODS)
    args = parser.parse_args()
    torch.set_num_threads(4)
    with threadpool_limits(limits=8):
        train_grid(args.dataset, args.models, args.report, args.reductions)


if __name__ == "__main__":
    main()
