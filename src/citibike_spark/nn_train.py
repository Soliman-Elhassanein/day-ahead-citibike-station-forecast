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
    l1_loss_fn,
    nb_loss_fn,
    poisson_loss_fn,
    smooth_l1_loss_fn,
    zinb_loss_fn,
)

DEFAULT_BATCH_SIZE = 16384
DEFAULT_EPOCHS_BY_SUITE = {"branch1": 15, "branch2": 8, "branch3": 5}
DEFAULT_SEED = 42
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
    exp_dir = models_dir / exp_id
    exp_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = exp_dir / "model.pt"

    torch.manual_seed(seed)
    model = build_model(model_type, data.feature_names, stats, model_kwargs).to(device)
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
                model, loss_fn, lambda m, x: m.predict_mean(x), data.x_valid, data.y_valid, device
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
                        "feature_names": data.feature_names,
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


def _prepare_gpu_suite(dataset: Path) -> tuple[DevelopmentData, dict, torch.Tensor, torch.Tensor]:
    if not torch.cuda.is_available():
        raise RuntimeError("Full-data NN investigation requires CUDA")
    torch.set_float32_matmul_precision("high")
    data = load_development_arrays(dataset)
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


if __name__ == "__main__":
    main()
