"""Training and checkpoint-verified evaluation loop for neural network experiments."""

import argparse
from collections.abc import Callable
from functools import partial
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from threadpoolctl import threadpool_limits
from torch import nn

from .full_training import READ_BATCH_SIZE
from .nn_eval import (
    DevelopmentData,
    file_sha256,
    load_development_arrays,
    nb_exact_median,
    poisson_exact_median,
    save_experiment_report,
    score_extended,
    zinb_exact_median,
)
from .nn_models import (
    build_model,
    fit_feature_stats,
    joint_sae_loss_fn,
    l1_loss_fn,
    nb_loss_fn,
    poisson_loss_fn,
    smooth_l1_loss_fn,
    zinb_loss_fn,
)

DEFAULT_BATCH_SIZE = 16384
DEFAULT_EPOCHS_BY_SUITE = {"branch1": 15, "branch2": 8, "branch3": 5, "branch4": 5}
DEFAULT_SEED = 42
ENSEMBLE_SEEDS = (42, 123, 777)
GRAD_CLIP_NORM = 5.0


def _eval_epoch(
    model: nn.Module,
    loss_fn: Callable[[nn.Module, torch.Tensor, torch.Tensor], torch.Tensor],
    pred_fn: Callable[[nn.Module, torch.Tensor], torch.Tensor],
    x_valid: np.ndarray,
    y_valid: np.ndarray,
    device: str,
) -> tuple[float, float, float, float]:
    """Compute validation loss, MAE, RMSE, and bias in bounded GPU chunks."""
    total_loss = 0.0
    abs_err = 0.0
    sq_err = 0.0
    signed_err = 0.0
    n_rows = len(x_valid)
    n_vals = n_rows * y_valid.shape[1]
    model.eval()
    with torch.inference_mode():
        for start in range(0, n_rows, READ_BATCH_SIZE):
            end = min(start + READ_BATCH_SIZE, n_rows)
            xb = torch.as_tensor(x_valid[start:end], device=device)
            yb = torch.as_tensor(y_valid[start:end], device=device)
            loss_val = loss_fn(model, xb, yb)
            preds = pred_fn(model, xb)
            err = preds.to(torch.float64) - yb.to(torch.float64)
            total_loss += float(loss_val.item()) * (end - start)
            abs_err += float(err.abs().sum().item())
            sq_err += float(err.square().sum().item())
            signed_err += float(err.sum().item())
    return (
        total_loss / n_rows,
        abs_err / n_vals,
        float(np.sqrt(sq_err / n_vals)),
        signed_err / n_vals,
    )


def _predict_chunks(
    model: nn.Module,
    pred_fn: Callable[[nn.Module, torch.Tensor], torch.Tensor],
    x_valid: np.ndarray,
    device: str,
) -> np.ndarray:
    """Run chunked inference on CPU validation array."""
    model.eval()
    chunks = []
    with torch.inference_mode():
        for start in range(0, len(x_valid), READ_BATCH_SIZE):
            xb = torch.as_tensor(x_valid[start : start + READ_BATCH_SIZE], device=device)
            chunks.append(pred_fn(model, xb).cpu().numpy())
    return np.concatenate(chunks)


def train_checkpoint(
    exp_id: str,
    model_type: str,
    model_kwargs: dict,
    loss_fn: Callable[[nn.Module, torch.Tensor, torch.Tensor], torch.Tensor],
    objective_name: str,
    feature_names: tuple[str, ...],
    stats: dict,
    x_train_dev: torch.Tensor,
    y_train_dev: torch.Tensor,
    x_valid,
    y_valid,
    models_dir: Path,
    *,
    epochs: int,
    batch_size: int,
    lr: float,
    weight_decay: float = 1e-4,
    calendar_weight_decay: float = 1e-2,
    evals_per_epoch: int = 1,
    seed: int = DEFAULT_SEED,
    device: str = "cuda",
) -> dict:
    """Train one model and keep the checkpoint with the lowest validation loss.

    Validation inputs may be host arrays or tensors already on ``device``.
    """
    exp_dir = models_dir / exp_id
    exp_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = exp_dir / "model.pt"

    torch.manual_seed(seed)
    model = build_model(model_type, feature_names, stats, model_kwargs).to(device)
    param_count = sum(p.numel() for p in model.parameters() if p.requires_grad)
    if hasattr(model, "param_groups"):
        groups = model.param_groups(lr, station_wd=weight_decay, calendar_wd=calendar_weight_decay)
    else:
        groups = [{"params": model.parameters(), "lr": lr, "weight_decay": weight_decay}]
    optimizer = torch.optim.AdamW(groups)
    total_eval_steps = epochs * evals_per_epoch
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=total_eval_steps, eta_min=1e-5
    )

    best_val_loss = float("inf")
    best_step = 0.0
    history = []
    started = perf_counter()

    for epoch in range(1, epochs + 1):
        order = torch.randperm(len(x_train_dev), device=device)
        chunks = order.chunk(evals_per_epoch)
        for sub_idx, sub_order in enumerate(chunks, start=1):
            model.train()
            total_train_loss = torch.zeros((), device=device, dtype=torch.float64)
            for idx in sub_order.split(batch_size):
                optimizer.zero_grad(set_to_none=True)
                loss = loss_fn(model, x_train_dev[idx], y_train_dev[idx])
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), GRAD_CLIP_NORM)
                optimizer.step()
                total_train_loss += loss.detach().to(torch.float64) * len(idx)

            train_loss = float(total_train_loss.item()) / len(sub_order)
            if not np.isfinite(train_loss):
                raise RuntimeError(f"{exp_id} epoch {epoch}: non-finite train loss {train_loss}")
            current_lr = float(optimizer.param_groups[0]["lr"])
            scheduler.step()

            val_loss, val_mae, val_rmse, val_bias = _eval_epoch(
                model, loss_fn, lambda m, x: m.predict_mean(x), x_valid, y_valid, device
            )
            step_progress = (epoch - 1) + sub_idx / evals_per_epoch
            history.append(
                {
                    "epoch": epoch,
                    "step": round(step_progress, 4),
                    "lr": round(current_lr, 8),
                    "train_loss": train_loss,
                    "val_loss": val_loss,
                    "val_mae": val_mae,
                    "val_rmse": val_rmse,
                    "val_bias": val_bias,
                }
            )
            print(
                f"[{exp_id}] step {step_progress:5.2f}/{epochs} lr={current_lr:.5f} "
                f"train_loss={train_loss:.5f} val_loss={val_loss:.5f} "
                f"val_mae={val_mae:.5f} val_bias={val_bias:+.5f}",
                flush=True,
            )
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_step = step_progress
                torch.save(
                    {
                        "model": model.state_dict(),
                        "model_type": model_type,
                        "feature_names": feature_names,
                        "stats": stats,
                        "model_kwargs": model_kwargs,
                        "objective": objective_name,
                        "best_step": step_progress,
                        "seed": seed,
                    },
                    ckpt_path,
                )

    train_seconds = perf_counter() - started
    del optimizer, scheduler, model, order, chunks
    if device == "cuda":
        torch.cuda.empty_cache()

    return {
        "param_count": param_count,
        "best_step": round(best_step, 4),
        "best_val_loss": best_val_loss,
        "fit_seconds": round(train_seconds, 3),
        "checkpoint_path": ckpt_path,
        "history": history,
    }


def fit_and_eval_nn(
    exp_id: str,
    description: str,
    model_type: str,
    model_kwargs: dict,
    loss_fn: Callable[[nn.Module, torch.Tensor, torch.Tensor], torch.Tensor],
    objective_name: str,
    data: DevelopmentData,
    stats: dict,
    x_train_dev: torch.Tensor,
    y_train_dev: torch.Tensor,
    models_dir: Path,
    *,
    epochs: int,
    batch_size: int,
    lr: float,
    weight_decay: float = 1e-4,
    calendar_weight_decay: float = 1e-2,
    evals_per_epoch: int = 1,
    track_name: str = "mean_calibrated",
    decode_median_fn: Callable[[nn.Module, torch.Tensor], torch.Tensor] | None = None,
    seed: int = DEFAULT_SEED,
    device: str = "cuda",
) -> dict:
    """Train one neural model, checkpoint best val loss, reload, and score validation."""
    trained = train_checkpoint(
        exp_id,
        model_type,
        model_kwargs,
        loss_fn,
        objective_name,
        data.feature_names,
        stats,
        x_train_dev,
        y_train_dev,
        data.x_valid,
        data.y_valid,
        models_dir,
        epochs=epochs,
        batch_size=batch_size,
        lr=lr,
        weight_decay=weight_decay,
        calendar_weight_decay=calendar_weight_decay,
        evals_per_epoch=evals_per_epoch,
        seed=seed,
        device=device,
    )
    ckpt_path = trained["checkpoint_path"]
    param_count = trained["param_count"]
    best_step = trained["best_step"]
    best_val_loss = trained["best_val_loss"]
    train_seconds = trained["fit_seconds"]
    history = trained["history"]

    ckpt = torch.load(ckpt_path, map_location=device, weights_only=True)
    restored = build_model(
        ckpt["model_type"], tuple(ckpt["feature_names"]), ckpt["stats"], ckpt["model_kwargs"]
    ).to(device)
    restored.load_state_dict(ckpt["model"])
    preds = _predict_chunks(restored, lambda m, x: m.predict_mean(x), data.x_valid, device)
    metrics = score_extended(
        data.y_valid,
        preds,
        data.x_valid,
        data.feature_names,
        data.slices,
        baseline=data.baseline_metrics,
    )
    median_metrics = None
    if decode_median_fn is not None:
        med_preds = _predict_chunks(restored, decode_median_fn, data.x_valid, device)
        median_metrics = score_extended(
            data.y_valid,
            med_preds,
            data.x_valid,
            data.feature_names,
            data.slices,
            baseline=data.baseline_metrics,
        )
    del restored
    if device == "cuda":
        torch.cuda.empty_cache()

    result = {
        "exp_id": exp_id,
        "description": description,
        "track": track_name,
        "objective": objective_name,
        "model_type": model_type,
        "model_kwargs": model_kwargs,
        "feature_count": len(data.feature_names),
        "param_count": param_count,
        "seed": seed,
        "epochs": epochs,
        "evals_per_epoch": evals_per_epoch,
        "batch_size": batch_size,
        "lr": lr,
        "weight_decay": weight_decay,
        "calendar_weight_decay": calendar_weight_decay,
        "best_step": round(best_step, 4),
        "best_val_loss": best_val_loss,
        "fit_seconds": round(train_seconds, 3),
        "checkpoint": str(ckpt_path),
        "model_sha256": file_sha256(ckpt_path),
        "history": history,
        "validation": metrics,
    }
    if median_metrics is not None:
        result["validation_exact_median"] = median_metrics
    return result


def _predict_from_checkpoint(
    ckpt_path: Path, data: DevelopmentData, device: str
) -> tuple[dict, np.ndarray]:
    """Reload a saved checkpoint with weights_only=True and return (ckpt_meta, preds)."""
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=True)
    restored = build_model(
        ckpt["model_type"], tuple(ckpt["feature_names"]), ckpt["stats"], ckpt["model_kwargs"]
    ).to(device)
    restored.load_state_dict(ckpt["model"])
    preds = _predict_chunks(restored, lambda m, x: m.predict_mean(x), data.x_valid, device)
    del restored
    if device == "cuda":
        torch.cuda.empty_cache()
    return ckpt, preds


def _checkpoint_matches(
    ckpt_path: Path,
    model_type: str,
    feature_names: tuple[str, ...],
    model_kwargs: dict,
    seed: int,
) -> bool:
    if not ckpt_path.exists():
        return False
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=True)
    return (
        ckpt.get("model_type") == model_type
        and tuple(ckpt.get("feature_names", ())) == tuple(feature_names)
        and ckpt.get("model_kwargs") == model_kwargs
        and ckpt.get("seed") == seed
    )


def summarize_multiseed_ensemble(
    seed_preds: list[np.ndarray],
    seed_records: list[dict],
    data: DevelopmentData,
    *,
    include_poisson_median: bool = False,
    include_median_ensemble: bool = False,
    device: str = "cuda",
) -> dict:
    """Compute per-seed mean/std stability and 3-seed ensemble scores."""
    stack = np.stack(seed_preds, axis=0)
    ens_mean = np.mean(stack, axis=0)
    ens_mean_metrics = score_extended(
        data.y_valid,
        ens_mean,
        data.x_valid,
        data.feature_names,
        data.slices,
        baseline=data.baseline_metrics,
    )

    def stat_summary(values: list[float]) -> dict:
        arr = np.asarray(values, dtype=np.float64)
        return {
            "mean": float(arr.mean()),
            "std": float(arr.std(ddof=1)) if len(arr) > 1 else 0.0,
        }

    stability = {
        "mean_mae": stat_summary([r["validation"]["all"]["mean_mae"] for r in seed_records]),
        "mean_rmse": stat_summary([r["validation"]["all"]["mean_rmse"] for r in seed_records]),
        "mean_bias": stat_summary([r["validation"]["all"]["mean_bias"] for r in seed_records]),
        "empty_mae": stat_summary([r["validation"]["empty"]["mean_mae"] for r in seed_records]),
        "full_mae": stat_summary([r["validation"]["full"]["mean_mae"] for r in seed_records]),
    }
    summary = {
        "seeds": seed_records,
        "stability_ddof1": stability,
        "ensemble_mean": ens_mean_metrics,
    }
    if include_poisson_median:
        med_chunks = []
        with torch.inference_mode():
            for start in range(0, len(ens_mean), READ_BATCH_SIZE):
                xb = torch.as_tensor(ens_mean[start : start + READ_BATCH_SIZE], device=device)
                med_chunks.append(poisson_exact_median(xb).cpu().numpy())
        ens_pois_med = np.concatenate(med_chunks)
        summary["ensemble_poisson_exact_median"] = score_extended(
            data.y_valid,
            ens_pois_med,
            data.x_valid,
            data.feature_names,
            data.slices,
            baseline=data.baseline_metrics,
        )
    if include_median_ensemble:
        ens_med = np.median(stack, axis=0)
        summary["ensemble_median_of_preds"] = score_extended(
            data.y_valid,
            ens_med,
            data.x_valid,
            data.feature_names,
            data.slices,
            baseline=data.baseline_metrics,
        )
    return summary


def _prepare_gpu_suite(
    dataset: Path, extra_features: tuple[str, ...] = ()
) -> tuple[DevelopmentData, dict, torch.Tensor, torch.Tensor]:
    if not torch.cuda.is_available():
        raise RuntimeError("Full-data NN investigation requires CUDA")
    torch.set_float32_matmul_precision("high")
    data = load_development_arrays(dataset, extra_features=extra_features)
    stats = fit_feature_stats(data.x_train, data.y_train, data.feature_names)
    x_train_gpu = torch.as_tensor(data.x_train, device="cuda")
    y_train_gpu = torch.as_tensor(data.y_train, device="cuda")
    return data, stats, x_train_gpu, y_train_gpu


def _suite_payload(suite: str, branch: str, data: DevelopmentData, experiments: list[dict]) -> dict:
    return {
        "suite": suite,
        "branch": branch,
        "dataset": str(data.dataset),
        "manifest_sha256": data.manifest_sha256,
        "train_rows": len(data.x_train),
        "validation_rows": len(data.x_valid),
        "features": list(data.feature_names),
        "device": torch.cuda.get_device_name(),
        "versions": {pkg: version(pkg) for pkg in ("numpy", "pyarrow", "scikit-learn", "torch")},
        "history_baseline": data.baseline_metrics,
        "experiments": experiments,
    }


def _decode_nb_median(model: nn.Module, x: torch.Tensor) -> torch.Tensor:
    log_mu, r = model(x)
    return nb_exact_median(torch.exp(log_mu), r)


def _decode_zinb_median(model: nn.Module, x: torch.Tensor) -> torch.Tensor:
    zero_logit, log_mu, r = model(x)
    return zinb_exact_median(torch.sigmoid(zero_logit), torch.exp(log_mu), r)


def run_branch1(
    dataset: Path, models_dir: Path, report_path: Path, *, epochs: int, batch_size: int, seed: int
) -> dict:
    """Run EXP-018, EXP-019, and EXP-020 on all labeled v005 development splits."""
    data, stats, x_train_gpu, y_train_gpu = _prepare_gpu_suite(dataset)
    specs = [
        (
            "EXP-018",
            "Log-link Poisson 64-32 MLP with cosine LR, grad clipping, and best-val checkpointing",
            "basic_log_mlp",
            {"hidden_widths": (64, 32)},
            1e-3,
        ),
        (
            "EXP-019",
            "Feature-engineered 64-32 Normalized MLP (missingness, log1p, zero flags, calendar emb)",
            "normalized_mlp",
            {"hidden_widths": (64, 32), "dropout": 0.05},
            2e-3,
        ),
        (
            "EXP-020",
            "Feature-engineered wider 256-128-64 Normalized MLP under Poisson NLL",
            "normalized_mlp",
            {"hidden_widths": (256, 128, 64), "dropout": 0.05},
            2e-3,
        ),
    ]
    experiments = [
        fit_and_eval_nn(
            exp_id,
            desc,
            mtype,
            mkwargs,
            poisson_loss_fn,
            "poisson_nll_log_link",
            data,
            stats,
            x_train_gpu,
            y_train_gpu,
            models_dir,
            epochs=epochs,
            batch_size=batch_size,
            lr=lr,
            seed=seed,
            device="cuda",
        )
        for exp_id, desc, mtype, mkwargs, lr in specs
    ]
    payload = _suite_payload("branch1", "exp/nn-training-and-features", data, experiments)
    save_experiment_report(report_path, payload)
    return payload


def run_branch2(
    dataset: Path, models_dir: Path, report_path: Path, *, epochs: int, batch_size: int, seed: int
) -> dict:
    """Run EXP-021, EXP-022, and EXP-023 comparing date-safe residual tabular architectures."""
    data, stats, x_train_gpu, y_train_gpu = _prepare_gpu_suite(dataset)
    specs = [
        (
            "EXP-021",
            "Date-safe two-tower residual-anchor Tabular ResNet (width=128) under Poisson NLL",
            {"arch": "resnet", "width": 128, "num_blocks": 3, "dropout": 0.10},
        ),
        (
            "EXP-022",
            "Periodic numerical embeddings (PLR) + date-safe residual Tabular ResNet under Poisson NLL",
            {"arch": "plr_resnet", "width": 128, "num_blocks": 3, "dropout": 0.10},
        ),
        (
            "EXP-023",
            "Deep & Cross v2 (DCN-v2) + date-safe residual Tabular ResNet under Poisson NLL",
            {"arch": "dcn_resnet", "width": 128, "num_blocks": 3, "dropout": 0.10},
        ),
    ]
    experiments = [
        fit_and_eval_nn(
            exp_id,
            desc,
            "datesafe_twotower",
            mkwargs,
            poisson_loss_fn,
            "poisson_nll_log_link",
            data,
            stats,
            x_train_gpu,
            y_train_gpu,
            models_dir,
            epochs=epochs,
            batch_size=batch_size,
            lr=2e-3,
            weight_decay=1e-4,
            calendar_weight_decay=1e-2,
            evals_per_epoch=2,
            decode_median_fn=lambda m, x: poisson_exact_median(m.predict_mean(x)),
            seed=seed,
            device="cuda",
        )
        for exp_id, desc, mkwargs in specs
    ]
    payload = _suite_payload("branch2", "exp/nn-residual-tabular-arch", data, experiments)
    save_experiment_report(report_path, payload)
    return payload


def run_branch3(
    dataset: Path, models_dir: Path, report_path: Path, *, epochs: int, batch_size: int, seed: int
) -> dict:
    """Run EXP-024..028 comparing Poisson, NB, ZINB, direct L1, and SmoothL1 on cleaned DCN-ResNet."""
    data, stats, x_train_gpu, y_train_gpu = _prepare_gpu_suite(dataset)
    base_kwargs = {
        "arch": "dcn_resnet",
        "width": 128,
        "num_blocks": 3,
        "dropout": 0.10,
        "calendar_mode": "linear_5flag",
        "month_harmonics": 1,
    }
    specs = [
        (
            "EXP-024",
            "Cleaned 5-flag linear calendar DCN-ResNet Poisson control (mean & exact median)",
            {**base_kwargs, "head_type": "poisson"},
            poisson_loss_fn,
            "poisson_nll_log_link",
            "mean_calibrated",
            lambda m, x: poisson_exact_median(m.predict_mean(x)),
        ),
        (
            "EXP-025",
            "Negative Binomial distributional DCN-ResNet (mean & exact median decoding)",
            {**base_kwargs, "head_type": "nb"},
            nb_loss_fn,
            "negative_binomial_nll",
            "mean_calibrated",
            _decode_nb_median,
        ),
        (
            "EXP-026",
            "Zero-Inflated Negative Binomial (ZINB) distributional DCN-ResNet (mean & exact median)",
            {**base_kwargs, "head_type": "zinb"},
            zinb_loss_fn,
            "zinb_nll",
            "mean_calibrated",
            _decode_zinb_median,
        ),
        (
            "EXP-027",
            "Direct L1 (MAE) count-space residual DCN-ResNet",
            {**base_kwargs, "head_type": "direct_count"},
            l1_loss_fn,
            "l1_direct",
            "mae_median",
            None,
        ),
        (
            "EXP-028-beta05",
            "SmoothL1 / Huber loss ablation (beta=0.5) on cleaned DCN-ResNet",
            {**base_kwargs, "head_type": "direct_count"},
            partial(smooth_l1_loss_fn, beta=0.5),
            "smooth_l1_beta_0.5",
            "huber_tradeoff",
            None,
        ),
        (
            "EXP-028-beta20",
            "SmoothL1 / Huber loss ablation (beta=2.0) on cleaned DCN-ResNet",
            {**base_kwargs, "head_type": "direct_count"},
            partial(smooth_l1_loss_fn, beta=2.0),
            "smooth_l1_beta_2.0",
            "huber_tradeoff",
            None,
        ),
    ]
    experiments = [
        fit_and_eval_nn(
            exp_id,
            desc,
            "datesafe_twotower",
            mkwargs,
            loss_fn,
            obj_name,
            data,
            stats,
            x_train_gpu,
            y_train_gpu,
            models_dir,
            epochs=epochs,
            batch_size=batch_size,
            lr=1e-3,
            weight_decay=1e-4,
            calendar_weight_decay=1e-1,
            evals_per_epoch=2,
            track_name=track_name,
            decode_median_fn=med_fn,
            seed=seed,
            device="cuda",
        )
        for exp_id, desc, mkwargs, loss_fn, obj_name, track_name, med_fn in specs
    ]
    payload = _suite_payload("branch3", "exp/nn-loss-and-distribution", data, experiments)
    save_experiment_report(report_path, payload)
    return payload


def _run_seed_family(
    prefix: str,
    description: str,
    model_kwargs: dict,
    loss_fn: Callable[[nn.Module, torch.Tensor, torch.Tensor], torch.Tensor],
    objective_name: str,
    track_name: str,
    reuse_exp_id: str,
    data: DevelopmentData,
    stats: dict,
    x_train_gpu: torch.Tensor,
    y_train_gpu: torch.Tensor,
    models_dir: Path,
    *,
    epochs: int,
    batch_size: int,
    include_poisson_median: bool = False,
    include_median_ensemble: bool = False,
) -> dict:
    """Train or reuse 3-seed runs and aggregate ensemble metrics."""
    seed_preds = []
    seed_records = []
    for seed in ENSEMBLE_SEEDS:
        reused_path = models_dir / reuse_exp_id / "model.pt"
        if seed == 42 and _checkpoint_matches(
            reused_path, "datesafe_twotower", data.feature_names, model_kwargs, seed
        ):
            ckpt, preds = _predict_from_checkpoint(reused_path, data, "cuda")
            metrics = score_extended(
                data.y_valid,
                preds,
                data.x_valid,
                data.feature_names,
                data.slices,
                baseline=data.baseline_metrics,
            )
            record = {
                "exp_id": f"{prefix}-seed{seed}",
                "reused_from": reuse_exp_id,
                "seed": seed,
                "best_step": ckpt.get("best_step"),
                "checkpoint": str(reused_path),
                "model_sha256": file_sha256(reused_path),
                "validation": metrics,
            }
            if include_poisson_median:
                med_chunks = []
                with torch.inference_mode():
                    for s in range(0, len(preds), READ_BATCH_SIZE):
                        xb = torch.as_tensor(preds[s : s + READ_BATCH_SIZE], device="cuda")
                        med_chunks.append(poisson_exact_median(xb).cpu().numpy())
                record["validation_exact_median"] = score_extended(
                    data.y_valid,
                    np.concatenate(med_chunks),
                    data.x_valid,
                    data.feature_names,
                    data.slices,
                    baseline=data.baseline_metrics,
                )
            print(
                f"[{prefix}-seed{seed}] reused {reuse_exp_id} MAE={metrics['all']['mean_mae']:.5f}",
                flush=True,
            )
        else:
            exp_id = f"{prefix}-seed{seed}"
            record = fit_and_eval_nn(
                exp_id,
                f"{description} (seed={seed})",
                "datesafe_twotower",
                model_kwargs,
                loss_fn,
                objective_name,
                data,
                stats,
                x_train_gpu,
                y_train_gpu,
                models_dir,
                epochs=epochs,
                batch_size=batch_size,
                lr=1e-3,
                weight_decay=1e-4,
                calendar_weight_decay=1e-1,
                evals_per_epoch=2,
                track_name=track_name,
                decode_median_fn=(
                    (lambda m, x: poisson_exact_median(m.predict_mean(x)))
                    if include_poisson_median
                    else None
                ),
                seed=seed,
                device="cuda",
            )
            _, preds = _predict_from_checkpoint(Path(record["checkpoint"]), data, "cuda")
        seed_preds.append(preds)
        seed_records.append(record)

    return {
        "exp_id": prefix,
        "description": description,
        "track": track_name,
        "objective": objective_name,
        "feature_count": len(data.feature_names),
        "model_kwargs": model_kwargs,
        **summarize_multiseed_ensemble(
            seed_preds,
            seed_records,
            data,
            include_poisson_median=include_poisson_median,
            include_median_ensemble=include_median_ensemble,
            device="cuda",
        ),
    }


def run_branch4(
    dataset: Path, models_dir: Path, report_path: Path, *, epochs: int, batch_size: int, seed: int
) -> dict:
    """Run EXP-029 (Joint SAE), EXP-031 (3-seed ensembles), and EXP-030 (19-feature ablation)."""
    data17, stats17, x17_gpu, y17_gpu = _prepare_gpu_suite(dataset)
    base_kwargs = {
        "arch": "dcn_resnet",
        "width": 128,
        "num_blocks": 3,
        "dropout": 0.10,
        "calendar_mode": "linear_5flag",
        "month_harmonics": 1,
    }
    exp029 = fit_and_eval_nn(
        "EXP-029",
        "Joint end-to-end 8-dim sparse autoencoder bottleneck + Poisson residual DCN-ResNet",
        "joint_sae_poisson",
        {"latent_dim": 8, "width": 128, "dropout": 0.10, "month_harmonics": 1},
        joint_sae_loss_fn,
        "poisson_nll_plus_sae_recon_l1",
        data17,
        stats17,
        x17_gpu,
        y17_gpu,
        models_dir,
        epochs=epochs,
        batch_size=batch_size,
        lr=1e-3,
        weight_decay=1e-4,
        calendar_weight_decay=1e-1,
        evals_per_epoch=2,
        track_name="mean_calibrated",
        decode_median_fn=lambda m, x: poisson_exact_median(m.predict_mean(x)),
        seed=seed,
        device="cuda",
    )

    exp031_track_a = _run_seed_family(
        "EXP-031-trackA",
        "3-seed stability & ensemble for Track A Poisson DCN-ResNet (17 features)",
        {**base_kwargs, "head_type": "poisson"},
        poisson_loss_fn,
        "poisson_nll_log_link",
        "mean_calibrated",
        "EXP-024",
        data17,
        stats17,
        x17_gpu,
        y17_gpu,
        models_dir,
        epochs=epochs,
        batch_size=batch_size,
        include_poisson_median=True,
    )
    exp031_track_b = _run_seed_family(
        "EXP-031-l1",
        "3-seed stability & ensemble for Track B direct L1 DCN-ResNet (17 features)",
        {**base_kwargs, "head_type": "direct_count"},
        l1_loss_fn,
        "l1_direct",
        "mae_median",
        "EXP-027",
        data17,
        stats17,
        x17_gpu,
        y17_gpu,
        models_dir,
        epochs=epochs,
        batch_size=batch_size,
        include_median_ensemble=True,
    )

    baseline17 = data17.baseline_metrics
    features17 = list(data17.feature_names)
    manifest_sha = data17.manifest_sha256
    train_rows = len(data17.x_train)
    valid_rows = len(data17.x_valid)

    del x17_gpu, y17_gpu, data17
    torch.cuda.empty_cache()

    extra_cols = ("departure_weeks_observed", "arrival_weeks_observed")
    data19, stats19, x19_gpu, y19_gpu = _prepare_gpu_suite(dataset, extra_features=extra_cols)
    exp030_track_a = fit_and_eval_nn(
        "EXP-030-trackA",
        "19-feature ablation adding departure/arrival weeks_observed (Track A Poisson)",
        "datesafe_twotower",
        {**base_kwargs, "head_type": "poisson"},
        poisson_loss_fn,
        "poisson_nll_log_link",
        data19,
        stats19,
        x19_gpu,
        y19_gpu,
        models_dir,
        epochs=epochs,
        batch_size=batch_size,
        lr=1e-3,
        weight_decay=1e-4,
        calendar_weight_decay=1e-1,
        evals_per_epoch=2,
        track_name="mean_calibrated_19f",
        decode_median_fn=lambda m, x: poisson_exact_median(m.predict_mean(x)),
        seed=seed,
        device="cuda",
    )
    exp030_l1 = fit_and_eval_nn(
        "EXP-030-l1",
        "19-feature ablation adding departure/arrival weeks_observed (Track B direct L1)",
        "datesafe_twotower",
        {**base_kwargs, "head_type": "direct_count"},
        l1_loss_fn,
        "l1_direct",
        data19,
        stats19,
        x19_gpu,
        y19_gpu,
        models_dir,
        epochs=epochs,
        batch_size=batch_size,
        lr=1e-3,
        weight_decay=1e-4,
        calendar_weight_decay=1e-1,
        evals_per_epoch=2,
        track_name="mae_median_19f",
        seed=seed,
        device="cuda",
    )

    payload = {
        "suite": "branch4",
        "branch": "exp/nn-hybrid-sae-and-ensemble",
        "dataset": str(dataset),
        "manifest_sha256": manifest_sha,
        "train_rows": train_rows,
        "validation_rows": valid_rows,
        "features_17": features17,
        "features_19": list(data19.feature_names),
        "device": torch.cuda.get_device_name(),
        "versions": {pkg: version(pkg) for pkg in ("numpy", "pyarrow", "scikit-learn", "torch")},
        "history_baseline": baseline17,
        "experiments": [exp029, exp030_track_a, exp030_l1],
        "ensembles": [exp031_track_a, exp031_track_b],
    }
    save_experiment_report(report_path, payload)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=tuple(DEFAULT_EPOCHS_BY_SUITE), required=True)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--models-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()
    epochs = DEFAULT_EPOCHS_BY_SUITE[args.suite] if args.epochs is None else args.epochs

    torch.set_num_threads(4)
    with threadpool_limits(limits=8):
        if args.suite == "branch1":
            run_branch1(
                args.dataset,
                args.models_dir,
                args.report,
                epochs=epochs,
                batch_size=args.batch_size,
                seed=args.seed,
            )
        elif args.suite == "branch2":
            run_branch2(
                args.dataset,
                args.models_dir,
                args.report,
                epochs=epochs,
                batch_size=args.batch_size,
                seed=args.seed,
            )
        elif args.suite == "branch3":
            run_branch3(
                args.dataset,
                args.models_dir,
                args.report,
                epochs=epochs,
                batch_size=args.batch_size,
                seed=args.seed,
            )
        elif args.suite == "branch4":
            run_branch4(
                args.dataset,
                args.models_dir,
                args.report,
                epochs=epochs,
                batch_size=args.batch_size,
                seed=args.seed,
            )


if __name__ == "__main__":
    main()
