"""Neural architectures, feature frontends, and train-only statistics for Citi Bike counts."""

import math

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from .model_grid import TARGETS

LOG_RATE_MIN = -12.0
LOG_RATE_MAX = 6.5

HISTORY_STAT_COLS = (
    "departures_mean_4w",
    "departures_variance_4w",
    "arrivals_mean_4w",
    "arrivals_variance_4w",
)
DISTANCE_COLS = (
    "days_since_previous_holiday",
    "days_until_next_holiday",
    "days_until_next_summer_break",
    "days_since_previous_small_break",
    "days_until_next_small_break",
    "days_since_previous_medium_break",
    "days_until_next_medium_break",
    "days_since_previous_large_break",
    "days_until_next_large_break",
)
MISSING_FLAG_COLS = (*HISTORY_STAT_COLS, "days_until_next_summer_break")
ZERO_FLAG_COLS = (
    "days_until_next_holiday",
    "days_until_next_small_break",
    "days_until_next_medium_break",
    "days_until_next_large_break",
    "days_until_next_summer_break",
    "departures_mean_4w",
    "arrivals_mean_4w",
)
INTERACTION_NAMES = (
    "total_mean_4w_log1p",
    "flow_asym_4w_log1p",
    "dep_dispersion_log1p",
    "arr_dispersion_log1p",
)
CAT_CARDINALITIES = (
    ("target_hour_ny", 24, 8, 0),
    ("day_of_week", 7, 4, 1),
    ("month", 12, 4, 1),
)


def _nan_mean_scale(matrix: np.ndarray) -> tuple[list[float], list[float]]:
    """Compute columnwise nanmean and nanstd in float64 without copying full arrays."""
    means = []
    scales = []
    for col in range(matrix.shape[1]):
        vals = matrix[:, col]
        valid = vals[~np.isnan(vals)]
        if len(valid) == 0:
            means.append(0.0)
            scales.append(1.0)
            continue
        mean = float(valid.mean(dtype=np.float64))
        std = float(valid.std(dtype=np.float64))
        means.append(mean)
        scales.append(1.0 if std == 0.0 else std)
    return means, scales


def _extract_continuous_block(x: np.ndarray, feature_names: tuple[str, ...]) -> np.ndarray:
    """Build raw continuous features (prior to standardization) in float32."""
    idx = {name: i for i, name in enumerate(feature_names)}
    dep_m = x[:, idx["departures_mean_4w"]].astype(np.float64)
    dep_v = x[:, idx["departures_variance_4w"]].astype(np.float64)
    arr_m = x[:, idx["arrivals_mean_4w"]].astype(np.float64)
    arr_v = x[:, idx["arrivals_variance_4w"]].astype(np.float64)

    cols = [
        np.log1p(np.maximum(x[:, idx[name]].astype(np.float64), 0.0))
        for name in (*HISTORY_STAT_COLS, *DISTANCE_COLS)
    ]
    dep_m_pos = np.maximum(dep_m, 0.0)
    arr_m_pos = np.maximum(arr_m, 0.0)
    dep_v_pos = np.maximum(dep_v, 0.0)
    arr_v_pos = np.maximum(arr_v, 0.0)
    cols.extend(
        [
            np.log1p(dep_m_pos + arr_m_pos),
            np.log1p(dep_m_pos) - np.log1p(arr_m_pos),
            np.log1p(dep_v_pos / (dep_m_pos + 1.0)),
            np.log1p(arr_v_pos / (arr_m_pos + 1.0)),
        ]
    )
    known_base = set(
        (
            *HISTORY_STAT_COLS,
            *DISTANCE_COLS,
            "target_hour_ny",
            "day_of_week",
            "month",
            "is_weekend",
        )
    )
    for name in feature_names:
        if name not in known_base:
            cols.append(x[:, idx[name]].astype(np.float64))
    return np.column_stack(cols).astype(np.float32)


def fit_feature_stats(
    x_train: np.ndarray, y_train: np.ndarray, feature_names: tuple[str, ...]
) -> dict:
    """Compute JSON/weights_only-safe normalization statistics strictly from train arrays."""
    raw_mean, raw_scale = _nan_mean_scale(x_train)
    cont_train = _extract_continuous_block(x_train, feature_names)
    cont_mean, cont_scale = _nan_mean_scale(cont_train)
    target_mean = y_train.mean(axis=0, dtype=np.float64).tolist()
    return {
        "raw_mean": raw_mean,
        "raw_scale": raw_scale,
        "cont_mean": cont_mean,
        "cont_scale": cont_scale,
        "target_mean": [float(v) for v in target_mean],
    }


class BasicStandardizedMLP(nn.Module):
    """Baseline MLP with train-only standardization and log-rate Poisson head."""

    def __init__(
        self,
        feature_names: tuple[str, ...],
        stats: dict,
        hidden_widths: tuple[int, ...] = (64, 32),
    ):
        super().__init__()
        self.feature_names = tuple(feature_names)
        self.register_buffer("mean", torch.tensor(stats["raw_mean"], dtype=torch.float32))
        self.register_buffer("scale", torch.tensor(stats["raw_scale"], dtype=torch.float32))
        layers: list[nn.Module] = []
        width = len(self.feature_names)
        for hidden_width in hidden_widths:
            layers.extend((nn.Linear(width, hidden_width), nn.ReLU()))
            width = hidden_width
        layers.append(nn.Linear(width, len(TARGETS)))
        self.net = nn.Sequential(*layers)

    def forward(self, raw_x: torch.Tensor) -> torch.Tensor:
        x = (raw_x - self.mean) / self.scale
        x = torch.nan_to_num(x, nan=0.0)
        return self.net(x).clamp(LOG_RATE_MIN, LOG_RATE_MAX)

    def predict_mean(self, raw_x: torch.Tensor) -> torch.Tensor:
        return torch.exp(self.forward(raw_x))


class RichFeatureFrontend(nn.Module):
    """GPU-friendly tabular feature engineering module operating directly on raw inputs."""

    def __init__(self, feature_names: tuple[str, ...], stats: dict):
        super().__init__()
        self.feature_names = tuple(feature_names)
        idx = {name: i for i, name in enumerate(self.feature_names)}
        self.hour_idx = idx["target_hour_ny"]
        self.dow_idx = idx["day_of_week"]
        self.month_idx = idx["month"]
        self.weekend_idx = idx["is_weekend"]
        self.dep_mean_idx = idx["departures_mean_4w"]
        self.dep_var_idx = idx["departures_variance_4w"]
        self.arr_mean_idx = idx["arrivals_mean_4w"]
        self.arr_var_idx = idx["arrivals_variance_4w"]
        self.dist_indices = [idx[name] for name in (*HISTORY_STAT_COLS, *DISTANCE_COLS)]
        self.missing_indices = [idx[name] for name in MISSING_FLAG_COLS]
        self.zero_indices = [idx[name] for name in ZERO_FLAG_COLS]

        known_base = set(
            (
                *HISTORY_STAT_COLS,
                *DISTANCE_COLS,
                "target_hour_ny",
                "day_of_week",
                "month",
                "is_weekend",
            )
        )
        self.extra_indices = [idx[name] for name in self.feature_names if name not in known_base]

        self.embeddings = nn.ModuleList(
            [nn.Embedding(card, dim) for _, card, dim, _ in CAT_CARDINALITIES]
        )
        self.register_buffer("cont_mean", torch.tensor(stats["cont_mean"], dtype=torch.float32))
        self.register_buffer("cont_scale", torch.tensor(stats["cont_scale"], dtype=torch.float32))
        self.register_buffer("target_mean", torch.tensor(stats["target_mean"], dtype=torch.float32))

        self.num_cont = len(stats["cont_mean"])
        # 22 dims from categorical embeddings + sin/cos, plus weekend + missing + zero flags.
        self.num_cat_and_flags = sum(dim + 2 for _, _, dim, _ in CAT_CARDINALITIES) + (
            1 + len(self.missing_indices) + len(self.zero_indices)
        )
        self.output_dim = self.num_cont + self.num_cat_and_flags

    def compute_anchor(self, raw_x: torch.Tensor) -> torch.Tensor:
        """Return non-negative four-week mean anchor, falling back to train target mean."""
        hist = torch.stack((raw_x[:, self.dep_mean_idx], raw_x[:, self.arr_mean_idx]), dim=1)
        fallback = self.target_mean.unsqueeze(0).expand_as(hist)
        return torch.where(torch.isnan(hist), fallback, hist).clamp_min(0.0)

    def encode_parts(self, raw_x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Return (standardized_continuous, categorical_embeddings_and_binary_flags)."""
        base_logs = torch.log1p(raw_x[:, self.dist_indices].clamp_min(0.0))
        dep_m = raw_x[:, self.dep_mean_idx].clamp_min(0.0)
        dep_v = raw_x[:, self.dep_var_idx].clamp_min(0.0)
        arr_m = raw_x[:, self.arr_mean_idx].clamp_min(0.0)
        arr_v = raw_x[:, self.arr_var_idx].clamp_min(0.0)
        interactions = torch.stack(
            (
                torch.log1p(dep_m + arr_m),
                torch.log1p(dep_m) - torch.log1p(arr_m),
                torch.log1p(dep_v / (dep_m + 1.0)),
                torch.log1p(arr_v / (arr_m + 1.0)),
            ),
            dim=1,
        )
        cont_parts = [base_logs, interactions]
        if self.extra_indices:
            cont_parts.append(raw_x[:, self.extra_indices])
        cont = torch.cat(cont_parts, dim=1)
        cont = torch.nan_to_num((cont - self.cont_mean) / self.cont_scale, nan=0.0)

        cat_parts: list[torch.Tensor] = []
        cat_cols = (
            (self.hour_idx, 24, 0),
            (self.dow_idx, 7, 1),
            (self.month_idx, 12, 1),
        )
        for emb, (col_idx, card, offset) in zip(self.embeddings, cat_cols, strict=True):
            codes = (
                torch.nan_to_num(raw_x[:, col_idx], nan=float(offset))
                .to(torch.int64)
                .sub(offset)
                .clamp(0, card - 1)
            )
            angles = (2.0 * math.pi / card) * codes.to(torch.float32)
            cat_parts.extend(
                (emb(codes), torch.sin(angles).unsqueeze(1), torch.cos(angles).unsqueeze(1))
            )

        weekend = torch.nan_to_num(raw_x[:, self.weekend_idx], nan=0.0).unsqueeze(1)
        missing_flags = torch.isnan(raw_x[:, self.missing_indices]).to(torch.float32)
        zero_flags = (raw_x[:, self.zero_indices] == 0.0).to(torch.float32)
        cat_and_flags = torch.cat([*cat_parts, weekend, missing_flags, zero_flags], dim=1)
        return cont, cat_and_flags

    def forward(self, raw_x: torch.Tensor) -> torch.Tensor:
        cont, cat_and_flags = self.encode_parts(raw_x)
        return torch.cat((cont, cat_and_flags), dim=1)


class NormalizedMLP(nn.Module):
    """Feature-engineered MLP with LayerNorm, SiLU, Dropout, and log-rate Poisson head."""

    def __init__(
        self,
        feature_names: tuple[str, ...],
        stats: dict,
        hidden_widths: tuple[int, ...] = (64, 32),
        dropout: float = 0.05,
    ):
        super().__init__()
        self.frontend = RichFeatureFrontend(feature_names, stats)
        layers: list[nn.Module] = []
        width = self.frontend.output_dim
        for hidden_width in hidden_widths:
            layers.extend(
                (
                    nn.Linear(width, hidden_width),
                    nn.LayerNorm(hidden_width),
                    nn.SiLU(),
                    nn.Dropout(dropout),
                )
            )
            width = hidden_width
        layers.append(nn.Linear(width, len(TARGETS)))
        self.backbone = nn.Sequential(*layers)

    def forward(self, raw_x: torch.Tensor) -> torch.Tensor:
        x = self.frontend(raw_x)
        return self.backbone(x).clamp(LOG_RATE_MIN, LOG_RATE_MAX)

    def predict_mean(self, raw_x: torch.Tensor) -> torch.Tensor:
        return torch.exp(self.forward(raw_x))


def build_model(
    model_type: str, feature_names: tuple[str, ...], stats: dict, model_kwargs: dict
) -> nn.Module:
    """Construct a model instance from checkpoint or suite configuration."""
    if model_type == "basic_log_mlp":
        return BasicStandardizedMLP(feature_names, stats, **model_kwargs)
    if model_type == "normalized_mlp":
        return NormalizedMLP(feature_names, stats, **model_kwargs)
    raise ValueError(f"Unknown model_type: {model_type}")


def poisson_loss_fn(model: nn.Module, raw_x: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Numerically stable log-link Poisson negative log-likelihood."""
    log_rate = model(raw_x)
    return F.poisson_nll_loss(log_rate, targets, log_input=True, full=True, reduction="mean")
