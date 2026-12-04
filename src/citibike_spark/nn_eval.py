"""Shared data loading, guardrails, scoring, and discrete median helpers for NN experiments."""

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import torch

from .full_training import READ_BATCH_SIZE
from .model_grid import FEATURES, HISTORY_MEANS, TARGETS, score
from .runtime import save_json

ALLOWED_SPLITS = ("train", "validation")
FORBIDDEN_INPUTS = frozenset(
    {
        "station_id",
        "was_empty",
        "was_full",
        "status_readings",
        "departures",
        "arrivals",
        "split",
    }
)


@dataclass
class DevelopmentData:
    """In-memory train and validation arrays with split and feature metadata."""

    dataset: Path
    manifest_sha256: str
    feature_names: tuple[str, ...]
    x_train: np.ndarray
    y_train: np.ndarray
    x_valid: np.ndarray
    y_valid: np.ndarray
    slices: dict[str, np.ndarray]
    baseline_metrics: dict
    fallback_mean: np.ndarray


def file_sha256(path: Path) -> str:
    """Return the hex SHA-256 digest of a file."""
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def validate_feature_names(extra_features: tuple[str, ...] = ()) -> tuple[str, ...]:
    """Combine base FEATURES with extra features after leakage and duplicate checks."""
    extras = tuple(extra_features)
    forbidden = sorted(set(extras) & FORBIDDEN_INPUTS)
    if forbidden:
        raise ValueError(f"Forbidden input features requested: {forbidden}")
    seen = set(FEATURES)
    duplicates = []
    for name in extras:
        if name in seen:
            duplicates.append(name)
        seen.add(name)
    if duplicates:
        raise ValueError(f"Duplicate features requested: {duplicates}")
    return (*FEATURES, *extras)


def _read_labeled_split(
    dataset: Path, split: str, size: int, feature_names: tuple[str, ...]
) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray]]:
    """Read a train or validation Parquet split; test split access is strictly rejected."""
    if split not in ALLOWED_SPLITS:
        raise ValueError(f"Split {split!r} is sealed or invalid; allowed splits: {ALLOWED_SPLITS}")
    x = np.empty((size, len(feature_names)), dtype=np.float32)
    y = np.empty((size, len(TARGETS)), dtype=np.float32)
    status = {"empty": "was_empty", "full": "was_full"} if split == "validation" else {}
    slices = {name: np.empty(size, dtype=bool) for name in status}
    fields = (*feature_names, *TARGETS, *status.values())
    offset = 0
    for part in sorted((dataset / f"split={split}").glob("*.parquet")):
        for batch in pq.ParquetFile(part).iter_batches(batch_size=READ_BATCH_SIZE, columns=fields):
            batch_end = offset + len(batch)
            rows = slice(offset, batch_end)
            for i, name in enumerate(feature_names):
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
    return x, y, slices


def load_development_arrays(dataset: Path, extra_features: tuple[str, ...] = ()) -> DevelopmentData:
    """Load train and validation splits plus the four-week history baseline metrics."""
    dataset = Path(dataset)
    feature_names = validate_feature_names(extra_features)
    manifest_path = dataset / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if not manifest.get("known_targets_only"):
        raise ValueError("Use a dataset export with known targets only")
    counts = {row["split"]: row["rows"] for row in manifest["splits"]}
    x_train, y_train, _ = _read_labeled_split(dataset, "train", counts["train"], feature_names)
    x_valid, y_valid, slices = _read_labeled_split(
        dataset, "validation", counts["validation"], feature_names
    )
    history = x_valid[:, [feature_names.index(name) for name in HISTORY_MEANS]]
    fallback = y_train.mean(axis=0, dtype=np.float64)
    baseline_pred = np.where(np.isnan(history), fallback, history)
    baseline = score_extended(y_valid, baseline_pred, x_valid, feature_names, slices, baseline=None)
    return DevelopmentData(
        dataset=dataset,
        manifest_sha256=file_sha256(manifest_path),
        feature_names=feature_names,
        x_train=x_train,
        y_train=y_train,
        x_valid=x_valid,
        y_valid=y_valid,
        slices=slices,
        baseline_metrics=baseline,
        fallback_mean=fallback.astype(np.float32),
    )


def score_extended(
    targets: np.ndarray,
    predictions: np.ndarray,
    x_valid: np.ndarray,
    feature_names: tuple[str, ...],
    slices: dict[str, np.ndarray],
    *,
    baseline: dict | None = None,
) -> dict:
    """Compute standard count metrics plus bias, mean RMSE, and diagnostic subset MAEs."""
    metrics = score(targets, predictions, slices, baseline=baseline)
    errors = predictions.astype(np.float64) - targets
    for name, mask in {"all": slice(None), **slices}.items():
        if metrics[name]["rows"] == 0:
            continue
        subset = errors[mask]
        bias = subset.mean(axis=0)
        metrics[name]["mean_rmse"] = float(
            np.mean([metrics[name][target]["rmse"] for target in TARGETS])
        )
        metrics[name]["mean_bias"] = float(bias.mean())
        for target, b in zip(TARGETS, bias, strict=True):
            metrics[name][target]["bias"] = float(b)

    def col(name: str) -> np.ndarray:
        return x_valid[:, feature_names.index(name)]

    dep_mean_4w = col("departures_mean_4w")
    dep_var_4w = col("departures_variance_4w")
    holiday_dist = col("days_until_next_holiday")
    hour = col("target_hour_ny")
    diag_masks = {
        "history_nan": np.isnan(dep_mean_4w),
        "history_zero": dep_mean_4w == 0,
        "var_nan": np.isnan(dep_var_4w),
        "holiday": holiday_dist == 0,
        "night_0_5": (hour >= 0) & (hour <= 5),
        "rush_hr": ((hour >= 7) & (hour <= 9)) | ((hour >= 17) & (hour <= 19)),
    }
    diagnostics = {}
    abs_err = np.abs(errors)
    for diag_name, mask in diag_masks.items():
        count = int(mask.sum())
        if count == 0:
            diagnostics[diag_name] = {"rows": 0}
            continue
        diagnostics[diag_name] = {
            "rows": count,
            "mean_mae": float(abs_err[mask].mean()),
            "departures_mae": float(abs_err[mask, 0].mean()),
            "departures_mean_pred": float(predictions[mask, 0].astype(np.float64).mean()),
            "departures_mean_target": float(targets[mask, 0].astype(np.float64).mean()),
        }
    metrics["diagnostics"] = diagnostics
    return metrics


def poisson_exact_median(lam: torch.Tensor) -> torch.Tensor:
    """Compute exact smallest integer k >= 0 with P(Poisson(lam) <= k) >= 0.5."""
    lam64 = lam.to(torch.float64).clamp_min(0.0)
    # Choi (1994) bounds: lam - ln(2) <= median <= lam + 1/3 for all lam >= 0.
    low = torch.clamp(torch.floor(lam64 - math.log(2.0)), min=0.0)
    candidates = low.unsqueeze(-1) + torch.arange(4, device=lam.device, dtype=torch.float64)
    cdfs = torch.where(
        lam64.unsqueeze(-1) == 0.0,
        torch.ones_like(candidates),
        torch.special.gammaincc(candidates + 1.0, lam64.unsqueeze(-1)),
    )
    hits = (cdfs >= 0.5).to(torch.int64)
    best_idx = torch.argmax(hits, dim=-1, keepdim=True)
    median = torch.gather(candidates, -1, best_idx).squeeze(-1)
    return median.to(lam.dtype)


def _nb_quantile(
    mu: torch.Tensor, r: torch.Tensor, target_cdf: torch.Tensor, max_steps: int = 1024
) -> torch.Tensor:
    """Compute exact smallest integer k >= 0 with P(NB(mu, r) <= k) >= target_cdf."""
    mu64 = mu.to(torch.float64).reshape(-1).clamp_min(0.0)
    r64 = r.to(torch.float64).reshape(-1).clamp_min(1e-6)
    target64 = target_cdf.to(torch.float64).reshape(-1)
    result = torch.zeros_like(mu64)
    if mu64.numel() == 0:
        return result.reshape(mu.shape).to(mu.dtype)

    q = r64 / (r64 + mu64)
    one_minus_q = mu64 / (r64 + mu64)
    log_p0 = r64 * torch.log(q.clamp_min(1e-300))

    # For astronomically high mu where even float64 p0 underflows, fall back to rounded mean.
    underflow = (mu64 > 0.0) & (log_p0 < -650.0)
    if underflow.any():
        result[underflow] = torch.round(mu64[underflow])

    p0 = torch.where(mu64 == 0.0, torch.ones_like(mu64), torch.exp(log_p0.clamp_min(-650.0)))
    cdf = p0.clone()
    active = torch.nonzero((~underflow) & (cdf < target64), as_tuple=False).squeeze(-1)

    p_act = p0[active]
    cdf_act = cdf[active]
    r_act = r64[active]
    omq_act = one_minus_q[active]
    tgt_act = target64[active]
    idx_act = active

    k = 0
    while idx_act.numel() > 0 and k < max_steps:
        k += 1
        p_act = p_act * ((k - 1.0 + r_act) / k) * omq_act
        cdf_act = cdf_act + p_act
        done = cdf_act >= tgt_act
        if done.any():
            result[idx_act[done]] = float(k)
            keep = ~done
            idx_act = idx_act[keep]
            p_act = p_act[keep]
            cdf_act = cdf_act[keep]
            r_act = r_act[keep]
            omq_act = omq_act[keep]
            tgt_act = tgt_act[keep]

    if idx_act.numel() > 0:
        result[idx_act] = torch.maximum(
            torch.full_like(idx_act, float(max_steps), dtype=torch.float64),
            torch.round(mu64[idx_act]),
        )
    return result.reshape(mu.shape).to(mu.dtype)


def nb_exact_median(mu: torch.Tensor, r: torch.Tensor) -> torch.Tensor:
    """Compute exact smallest integer k >= 0 with P(NB(mu, r) <= k) >= 0.5."""
    return _nb_quantile(mu, r, torch.full_like(mu, 0.5))


def zinb_exact_median(pi: torch.Tensor, mu: torch.Tensor, r: torch.Tensor) -> torch.Tensor:
    """Compute exact smallest integer k >= 0 with P(ZINB(pi, mu, r) <= k) >= 0.5."""
    pi64 = pi.to(torch.float64).clamp(0.0, 1.0 - 1e-12)
    target_cdf = ((0.5 - pi64) / (1.0 - pi64)).clamp_min(0.0)
    median = _nb_quantile(mu.to(torch.float64), r.to(torch.float64), target_cdf)
    return torch.where(pi64 >= 0.5, torch.zeros_like(median), median).to(mu.dtype)


def save_experiment_report(path: Path, payload: dict) -> None:
    """Save a structured experiment report JSON atomically."""
    save_json(path, payload)
