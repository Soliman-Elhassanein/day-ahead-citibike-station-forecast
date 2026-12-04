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
STATION_MISSING_FLAG_COLS = HISTORY_STAT_COLS
STATION_ZERO_FLAG_COLS = ("departures_mean_4w", "arrivals_mean_4w")
CALENDAR_ACTIVE_FLAG_COLS = (
    "days_until_next_holiday",
    "days_until_next_small_break",
    "days_until_next_medium_break",
    "days_until_next_large_break",
    "days_until_next_summer_break",
)
ZERO_FLAG_COLS = (*CALENDAR_ACTIVE_FLAG_COLS, *STATION_ZERO_FLAG_COLS)
CAT_CARDINALITIES = (
    ("target_hour_ny", 24, 8, 0),
    ("day_of_week", 7, 4, 1),
    ("month", 12, 4, 1),
)
STATION_CAT_CARDINALITIES = (
    ("target_hour_ny", 24, 8, 0),
    ("day_of_week", 7, 4, 1),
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


def _station_continuous_cols(x: np.ndarray, feature_names: tuple[str, ...]) -> list[np.ndarray]:
    """Build raw station-history, interaction, and extra continuous columns."""
    idx = {name: i for i, name in enumerate(feature_names)}
    dep_m = x[:, idx["departures_mean_4w"]].astype(np.float64)
    dep_v = x[:, idx["departures_variance_4w"]].astype(np.float64)
    arr_m = x[:, idx["arrivals_mean_4w"]].astype(np.float64)
    arr_v = x[:, idx["arrivals_variance_4w"]].astype(np.float64)

    cols = [
        np.log1p(np.maximum(x[:, idx[name]].astype(np.float64), 0.0)) for name in HISTORY_STAT_COLS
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
    return cols


def _extract_continuous_block(x: np.ndarray, feature_names: tuple[str, ...]) -> np.ndarray:
    """Build raw continuous features for Branch 1 frontend (includes log1p distances)."""
    idx = {name: i for i, name in enumerate(feature_names)}
    station_cols = _station_continuous_cols(x, feature_names)
    dist_cols = [
        np.log1p(np.maximum(x[:, idx[name]].astype(np.float64), 0.0)) for name in DISTANCE_COLS
    ]
    return np.column_stack([*station_cols[:4], *dist_cols, *station_cols[4:]]).astype(np.float32)


def fit_feature_stats(
    x_train: np.ndarray, y_train: np.ndarray, feature_names: tuple[str, ...]
) -> dict:
    """Compute JSON/weights_only-safe normalization statistics strictly from train arrays."""
    raw_mean, raw_scale = _nan_mean_scale(x_train)
    cont_train = _extract_continuous_block(x_train, feature_names)
    cont_mean, cont_scale = _nan_mean_scale(cont_train)
    station_cont = np.column_stack(_station_continuous_cols(x_train, feature_names)).astype(
        np.float32
    )
    station_cont_mean, station_cont_scale = _nan_mean_scale(station_cont)
    target_mean = y_train.mean(axis=0, dtype=np.float64).tolist()
    return {
        "raw_mean": raw_mean,
        "raw_scale": raw_scale,
        "cont_mean": cont_mean,
        "cont_scale": cont_scale,
        "station_cont_mean": station_cont_mean,
        "station_cont_scale": station_cont_scale,
        "target_mean": [float(v) for v in target_mean],
    }


def _compute_anchor(
    raw_x: torch.Tensor, dep_idx: int, arr_idx: int, target_mean: torch.Tensor
) -> torch.Tensor:
    hist = torch.stack((raw_x[:, dep_idx], raw_x[:, arr_idx]), dim=1)
    fallback = target_mean.unsqueeze(0).expand_as(hist)
    return torch.where(torch.isnan(hist), fallback, hist).clamp_min(0.0)


def _compute_station_interactions(
    raw_x: torch.Tensor, dep_m_idx: int, dep_v_idx: int, arr_m_idx: int, arr_v_idx: int
) -> torch.Tensor:
    dep_m = raw_x[:, dep_m_idx].clamp_min(0.0)
    dep_v = raw_x[:, dep_v_idx].clamp_min(0.0)
    arr_m = raw_x[:, arr_m_idx].clamp_min(0.0)
    arr_v = raw_x[:, arr_v_idx].clamp_min(0.0)
    return torch.stack(
        (
            torch.log1p(dep_m + arr_m),
            torch.log1p(dep_m) - torch.log1p(arr_m),
            torch.log1p(dep_v / (dep_m + 1.0)),
            torch.log1p(arr_v / (arr_m + 1.0)),
        ),
        dim=1,
    )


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
    """Branch 1 GPU tabular feature frontend operating directly on raw inputs."""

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
        self.num_cat_and_flags = sum(dim + 2 for _, _, dim, _ in CAT_CARDINALITIES) + (
            1 + len(self.missing_indices) + len(self.zero_indices)
        )
        self.output_dim = self.num_cont + self.num_cat_and_flags

    def compute_anchor(self, raw_x: torch.Tensor) -> torch.Tensor:
        return _compute_anchor(raw_x, self.dep_mean_idx, self.arr_mean_idx, self.target_mean)

    def encode_parts(self, raw_x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        base_logs = torch.log1p(raw_x[:, self.dist_indices].clamp_min(0.0))
        interactions = _compute_station_interactions(
            raw_x, self.dep_mean_idx, self.dep_var_idx, self.arr_mean_idx, self.arr_var_idx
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


class DateSafeFeatureFrontend(nn.Module):
    """Two-tower frontend isolating station-hour features from calendar date features."""

    def __init__(
        self,
        feature_names: tuple[str, ...],
        stats: dict,
        calendar_noise: float = 0.02,
        month_harmonics: int = 2,
    ):
        super().__init__()
        if month_harmonics not in (1, 2):
            raise ValueError(f"month_harmonics must be 1 or 2, got {month_harmonics}")
        self.feature_names = tuple(feature_names)
        self.calendar_noise = calendar_noise
        self.month_harmonics = month_harmonics
        idx = {name: i for i, name in enumerate(self.feature_names)}
        self.hour_idx = idx["target_hour_ny"]
        self.dow_idx = idx["day_of_week"]
        self.month_idx = idx["month"]
        self.weekend_idx = idx["is_weekend"]
        self.dep_mean_idx = idx["departures_mean_4w"]
        self.dep_var_idx = idx["departures_variance_4w"]
        self.arr_mean_idx = idx["arrivals_mean_4w"]
        self.arr_var_idx = idx["arrivals_variance_4w"]
        self.holiday_idx = idx["days_until_next_holiday"]
        self.summer_idx = idx["days_until_next_summer_break"]

        self.history_indices = [idx[name] for name in HISTORY_STAT_COLS]
        self.station_missing_indices = [idx[name] for name in STATION_MISSING_FLAG_COLS]
        self.station_zero_indices = [idx[name] for name in STATION_ZERO_FLAG_COLS]
        self.dist_indices = [idx[name] for name in DISTANCE_COLS]
        self.cal_active_indices = [idx[name] for name in CALENDAR_ACTIVE_FLAG_COLS]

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
            [nn.Embedding(card, dim) for _, card, dim, _ in STATION_CAT_CARDINALITIES]
        )
        self.register_buffer(
            "station_cont_mean", torch.tensor(stats["station_cont_mean"], dtype=torch.float32)
        )
        self.register_buffer(
            "station_cont_scale", torch.tensor(stats["station_cont_scale"], dtype=torch.float32)
        )
        self.register_buffer("target_mean", torch.tensor(stats["target_mean"], dtype=torch.float32))

        self.cont_dim = len(stats["station_cont_mean"])
        # Hour (10) + DoW (6) + month harmonics (2*K) + weekend (1) + 4 missing + 2 zero + holiday (1)
        self.slot_flags_dim = 24 + 2 * self.month_harmonics
        self.station_dim = self.cont_dim + self.slot_flags_dim
        self.cal_dim = len(DISTANCE_COLS) * 2 + len(CALENDAR_ACTIVE_FLAG_COLS) + 4
        self.cal_active_dim = len(CALENDAR_ACTIVE_FLAG_COLS)

    def compute_anchor(self, raw_x: torch.Tensor) -> torch.Tensor:
        return _compute_anchor(raw_x, self.dep_mean_idx, self.arr_mean_idx, self.target_mean)

    def encode_active_flags(self, raw_x: torch.Tensor) -> torch.Tensor:
        """Return only the 5 binary active holiday/school-break flags."""
        return (raw_x[:, self.cal_active_indices] == 0.0).to(torch.float32)

    def encode_station(self, raw_x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Return (cont_station, slot_flags) without computing calendar distance kernels."""
        hist_logs = torch.log1p(raw_x[:, self.history_indices].clamp_min(0.0))
        interactions = _compute_station_interactions(
            raw_x, self.dep_mean_idx, self.dep_var_idx, self.arr_mean_idx, self.arr_var_idx
        )
        cont_parts = [hist_logs, interactions]
        if self.extra_indices:
            cont_parts.append(raw_x[:, self.extra_indices])
        cont = torch.cat(cont_parts, dim=1)
        cont = torch.nan_to_num((cont - self.station_cont_mean) / self.station_cont_scale, nan=0.0)

        hour_codes = torch.nan_to_num(raw_x[:, self.hour_idx], nan=0.0).to(torch.int64).clamp(0, 23)
        dow_codes = (
            torch.nan_to_num(raw_x[:, self.dow_idx], nan=1.0).to(torch.int64).sub(1).clamp(0, 6)
        )
        month_codes = (
            torch.nan_to_num(raw_x[:, self.month_idx], nan=1.0).to(torch.int64).sub(1).clamp(0, 11)
        )

        hour_ang = (2.0 * math.pi / 24.0) * hour_codes.to(torch.float32)
        dow_ang = (2.0 * math.pi / 7.0) * dow_codes.to(torch.float32)
        month_ang = (2.0 * math.pi / 12.0) * month_codes.to(torch.float32)
        hour_sc = torch.stack((torch.sin(hour_ang), torch.cos(hour_ang)), dim=1)
        dow_sc = torch.stack((torch.sin(dow_ang), torch.cos(dow_ang)), dim=1)
        month_terms = [torch.sin(month_ang), torch.cos(month_ang)]
        if self.month_harmonics == 2:
            month_terms.extend((torch.sin(2.0 * month_ang), torch.cos(2.0 * month_ang)))
        month_harm = torch.stack(month_terms, dim=1)

        weekend = torch.nan_to_num(raw_x[:, self.weekend_idx], nan=0.0).unsqueeze(1)
        st_missing = torch.isnan(raw_x[:, self.station_missing_indices]).to(torch.float32)
        st_zero = (raw_x[:, self.station_zero_indices] == 0.0).to(torch.float32)
        is_holiday = (raw_x[:, self.holiday_idx] == 0.0).to(torch.float32).unsqueeze(1)

        slot_flags = torch.cat(
            (
                self.embeddings[0](hour_codes),
                hour_sc,
                self.embeddings[1](dow_codes),
                dow_sc,
                month_harm,
                weekend,
                st_missing,
                st_zero,
                is_holiday,
            ),
            dim=1,
        )
        return cont, slot_flags

    def encode_streams(
        self, raw_x: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Return (cont_station, slot_flags, cal_features)."""
        cont, slot_flags = self.encode_station(raw_x)
        dists = raw_x[:, self.dist_indices].clamp_min(0.0)
        is_nan_dist = torch.isnan(dists)
        k2 = torch.where(is_nan_dist, 0.0, torch.exp(-dists / 2.0))
        k7 = torch.where(is_nan_dist, 0.0, torch.exp(-dists / 7.0))
        kernels = torch.cat((k2, k7), dim=1)
        if self.training and self.calendar_noise > 0.0:
            kernels = kernels + self.calendar_noise * torch.randn_like(kernels)

        cal_active = self.encode_active_flags(raw_x)
        summer_nan = torch.isnan(raw_x[:, self.summer_idx]).to(torch.float32).unsqueeze(1)
        weekend = torch.nan_to_num(raw_x[:, self.weekend_idx], nan=0.0).unsqueeze(1)
        hour_codes = torch.nan_to_num(raw_x[:, self.hour_idx], nan=0.0).to(torch.int64).clamp(0, 23)
        hour_ang = (2.0 * math.pi / 24.0) * hour_codes.to(torch.float32)
        hour_sc = torch.stack((torch.sin(hour_ang), torch.cos(hour_ang)), dim=1)
        cal_features = torch.cat((kernels, cal_active, summer_nan, weekend, hour_sc), dim=1)
        return cont, slot_flags, cal_features


class PreNormResBlock(nn.Module):
    """Pre-norm residual block for tabular representations."""

    def __init__(self, width: int, dropout: float = 0.10):
        super().__init__()
        self.block = nn.Sequential(
            nn.LayerNorm(width),
            nn.Linear(width, width),
            nn.SiLU(),
            nn.Dropout(dropout),
            nn.Linear(width, width),
            nn.Dropout(dropout),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + self.block(x)


class CalendarTower(nn.Module):
    """Small, strongly regularized calendar adjustment subnetwork."""

    def __init__(self, in_dim: int, hidden_dim: int = 32, out_dim: int = 2, dropout: float = 0.25):
        super().__init__()
        out_linear = nn.Linear(hidden_dim, out_dim)
        nn.init.zeros_(out_linear.weight)
        nn.init.zeros_(out_linear.bias)
        self.net = nn.Sequential(
            nn.Linear(in_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.SiLU(),
            nn.Dropout(dropout),
            out_linear,
        )

    def forward(self, cal_x: torch.Tensor) -> torch.Tensor:
        return self.net(cal_x)


class PeriodicNumericalEmbedding(nn.Module):
    """Learnable periodic Fourier embeddings (PLR) per continuous scalar feature."""

    def __init__(self, num_features: int, n_freq: int = 8, embed_dim: int = 12, sigma: float = 0.5):
        super().__init__()
        self.freqs = nn.Parameter(torch.randn(num_features, n_freq) * sigma)
        self.proj_weight = nn.Parameter(
            torch.randn(num_features, n_freq * 2, embed_dim) / math.sqrt(n_freq * 2)
        )
        self.proj_bias = nn.Parameter(torch.zeros(num_features, embed_dim))

    def forward(self, cont: torch.Tensor) -> torch.Tensor:
        angles = (2.0 * math.pi) * cont.unsqueeze(-1) * self.freqs.unsqueeze(0)
        periodic = torch.cat((torch.sin(angles), torch.cos(angles)), dim=-1)
        embedded = torch.einsum("bci,cid->bcd", periodic, self.proj_weight) + self.proj_bias
        return F.silu(embedded).flatten(start_dim=1)


class CrossNetV2(nn.Module):
    """Normalized Deep & Cross v2 interaction layers."""

    def __init__(self, dim: int, num_layers: int = 3):
        super().__init__()
        self.cross_linears = nn.ModuleList([nn.Linear(dim, dim) for _ in range(num_layers)])
        self.norms = nn.ModuleList([nn.LayerNorm(dim) for _ in range(num_layers)])

    def forward(self, x0: torch.Tensor) -> torch.Tensor:
        x = x0
        for linear, norm in zip(self.cross_linears, self.norms, strict=True):
            x = norm(x0 * linear(x) + x)
        return x


class DateSafeTwoTowerModel(nn.Module):
    """Two-tower residual-anchor network supporting ResNet/PLR/DCN and Poisson/NB/ZINB/L1 heads."""

    def __init__(
        self,
        feature_names: tuple[str, ...],
        stats: dict,
        arch: str = "resnet",
        width: int = 128,
        num_blocks: int = 3,
        dropout: float = 0.10,
        calendar_hidden: int = 32,
        calendar_dropout: float = 0.25,
        calendar_noise: float = 0.02,
        calendar_mode: str = "tower",
        month_harmonics: int = 2,
        head_type: str = "poisson",
        out_dim: int = len(TARGETS),
    ):
        super().__init__()
        if calendar_mode not in ("tower", "linear_5flag"):
            raise ValueError(f"Unknown calendar_mode: {calendar_mode}")
        if head_type not in ("poisson", "nb", "zinb", "direct_count"):
            raise ValueError(f"Unknown head_type: {head_type}")
        self.arch = arch
        self.calendar_mode = calendar_mode
        self.head_type = head_type
        self.frontend = DateSafeFeatureFrontend(
            feature_names,
            stats,
            calendar_noise=calendar_noise,
            month_harmonics=month_harmonics,
        )
        if calendar_mode == "tower":
            self.calendar_tower: nn.Module = CalendarTower(
                self.frontend.cal_dim,
                hidden_dim=calendar_hidden,
                out_dim=out_dim,
                dropout=calendar_dropout,
            )
        else:
            cal_linear = nn.Linear(self.frontend.cal_active_dim, out_dim, bias=False)
            nn.init.zeros_(cal_linear.weight)
            self.calendar_tower = cal_linear

        if arch == "plr_resnet":
            n_freq, embed_dim = 8, 12
            self.plr = PeriodicNumericalEmbedding(
                self.frontend.cont_dim, n_freq=n_freq, embed_dim=embed_dim
            )
            station_in_dim = self.frontend.cont_dim * (1 + embed_dim) + self.frontend.slot_flags_dim
        else:
            self.plr = None
            station_in_dim = self.frontend.station_dim

        self.cross = CrossNetV2(station_in_dim, num_layers=3) if arch == "dcn_resnet" else None

        self.station_stem = nn.Sequential(
            nn.Linear(station_in_dim, width),
            nn.LayerNorm(width),
            nn.SiLU(),
        )
        self.station_blocks = nn.Sequential(
            *[PreNormResBlock(width, dropout=dropout) for _ in range(num_blocks)]
        )
        self.station_norm = nn.LayerNorm(width)

        repr_dim = width + station_in_dim if arch == "dcn_resnet" else width
        self.station_head = nn.Linear(repr_dim, out_dim)
        nn.init.zeros_(self.station_head.weight)
        nn.init.zeros_(self.station_head.bias)

        self.r_head: nn.Linear | None = None
        self.zero_head: nn.Linear | None = None
        if head_type in ("nb", "zinb"):
            self.r_head = nn.Linear(repr_dim, out_dim)
            nn.init.zeros_(self.r_head.weight)
            nn.init.constant_(self.r_head.bias, 1.0)
        if head_type == "zinb":
            self.zero_head = nn.Linear(repr_dim, out_dim)
            nn.init.zeros_(self.zero_head.weight)
            nn.init.constant_(self.zero_head.bias, -2.0)

    def param_groups(
        self, lr: float, station_wd: float = 1e-4, calendar_wd: float = 1e-2
    ) -> list[dict]:
        """Separate weight decay between the high-N station tower and regularized calendar head."""
        cal_params = list(self.calendar_tower.parameters())
        cal_ids = {id(p) for p in cal_params}
        station_params = [p for p in self.parameters() if id(p) not in cal_ids]
        return [
            {"params": station_params, "lr": lr, "weight_decay": station_wd},
            {"params": cal_params, "lr": lr, "weight_decay": calendar_wd},
        ]

    def _encode_station_and_calendar(
        self, raw_x: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        anchor = self.frontend.compute_anchor(raw_x)
        if self.calendar_mode == "tower":
            cont, slot_flags, cal_x = self.frontend.encode_streams(raw_x)
        else:
            cont, slot_flags = self.frontend.encode_station(raw_x)
            cal_x = self.frontend.encode_active_flags(raw_x)

        if self.plr is not None:
            station_in = torch.cat((cont, self.plr(cont), slot_flags), dim=1)
        else:
            station_in = torch.cat((cont, slot_flags), dim=1)

        h = self.station_norm(self.station_blocks(self.station_stem(station_in)))
        if self.cross is not None:
            h = torch.cat((h, self.cross(station_in)), dim=1)
        residual = self.station_head(h) + self.calendar_tower(cal_x)
        return anchor, h, residual

    def raw_residuals(self, raw_x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        anchor, _, residual = self._encode_station_and_calendar(raw_x)
        return anchor, residual

    def forward(self, raw_x: torch.Tensor):
        anchor, h, residual = self._encode_station_and_calendar(raw_x)
        if self.head_type == "direct_count":
            return anchor + residual

        log_mu = (torch.log(anchor + 0.05) + residual).clamp(LOG_RATE_MIN, LOG_RATE_MAX)
        if self.head_type == "poisson":
            return log_mu

        assert self.r_head is not None
        r = F.softplus(self.r_head(h)).clamp(1e-3, 1e4)
        if self.head_type == "nb":
            return log_mu, r

        assert self.zero_head is not None
        zero_logit = self.zero_head(h).clamp(-10.0, 10.0)
        return zero_logit, log_mu, r

    def predict_mean(self, raw_x: torch.Tensor) -> torch.Tensor:
        out = self.forward(raw_x)
        if self.head_type == "direct_count":
            return out.clamp_min(0.0)
        if self.head_type == "poisson":
            return torch.exp(out)
        if self.head_type == "nb":
            return torch.exp(out[0])
        zero_logit, log_mu, _ = out
        return torch.sigmoid(-zero_logit) * torch.exp(log_mu)


class JointSAEPoissonModel(nn.Module):
    """End-to-end 8-dim sparse bottleneck + reconstruction + residual-anchor Poisson model."""

    def __init__(
        self,
        feature_names: tuple[str, ...],
        stats: dict,
        latent_dim: int = 8,
        width: int = 128,
        dropout: float = 0.10,
        month_harmonics: int = 1,
    ):
        super().__init__()
        self.frontend = DateSafeFeatureFrontend(
            feature_names, stats, calendar_noise=0.0, month_harmonics=month_harmonics
        )
        station_dim = self.frontend.station_dim
        self.encoder = nn.Sequential(
            nn.Linear(station_dim, 64),
            nn.LayerNorm(64),
            nn.SiLU(),
            nn.Linear(64, latent_dim),
        )
        self.decoder = nn.Sequential(
            nn.Linear(latent_dim, 64),
            nn.LayerNorm(64),
            nn.SiLU(),
            nn.Linear(64, station_dim),
        )
        self.head_stem = nn.Sequential(
            nn.Linear(latent_dim, width),
            nn.LayerNorm(width),
            nn.SiLU(),
            PreNormResBlock(width, dropout=dropout),
            nn.LayerNorm(width),
        )
        self.station_head = nn.Linear(width, len(TARGETS))
        nn.init.zeros_(self.station_head.weight)
        nn.init.zeros_(self.station_head.bias)
        self.calendar_tower = nn.Linear(self.frontend.cal_active_dim, len(TARGETS), bias=False)
        nn.init.zeros_(self.calendar_tower.weight)

    def param_groups(
        self, lr: float, station_wd: float = 1e-4, calendar_wd: float = 1e-1
    ) -> list[dict]:
        cal_params = list(self.calendar_tower.parameters())
        cal_ids = {id(p) for p in cal_params}
        station_params = [p for p in self.parameters() if id(p) not in cal_ids]
        return [
            {"params": station_params, "lr": lr, "weight_decay": station_wd},
            {"params": cal_params, "lr": lr, "weight_decay": calendar_wd},
        ]

    def forward_with_recon(
        self, raw_x: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        anchor = self.frontend.compute_anchor(raw_x)
        cont, slot_flags = self.frontend.encode_station(raw_x)
        station_in = torch.cat((cont, slot_flags), dim=1)
        z = self.encoder(station_in)
        recon = self.decoder(z)
        h = self.head_stem(z)
        residual = self.station_head(h) + self.calendar_tower(
            self.frontend.encode_active_flags(raw_x)
        )
        log_rate = (torch.log(anchor + 0.05) + residual).clamp(LOG_RATE_MIN, LOG_RATE_MAX)
        return log_rate, z, recon, station_in.detach()

    def forward(self, raw_x: torch.Tensor) -> torch.Tensor:
        return self.forward_with_recon(raw_x)[0]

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
    if model_type == "datesafe_twotower":
        return DateSafeTwoTowerModel(feature_names, stats, **model_kwargs)
    if model_type == "joint_sae_poisson":
        return JointSAEPoissonModel(feature_names, stats, **model_kwargs)
    raise ValueError(f"Unknown model_type: {model_type}")


def poisson_loss_fn(model: nn.Module, raw_x: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Numerically stable log-link Poisson negative log-likelihood."""
    log_rate = model(raw_x)
    return F.poisson_nll_loss(log_rate, targets, log_input=True, full=True, reduction="mean")


def joint_sae_loss_fn(
    model: nn.Module,
    raw_x: torch.Tensor,
    targets: torch.Tensor,
    *,
    recon_weight: float = 0.1,
    l1_weight: float = 0.01,
) -> torch.Tensor:
    """Joint Poisson NLL plus auxiliary reconstruction and latent sparsity penalties during training."""
    log_rate, z, recon, station_in = model.forward_with_recon(raw_x)
    nll = F.poisson_nll_loss(log_rate, targets, log_input=True, full=True, reduction="mean")
    if not model.training:
        return nll
    return nll + recon_weight * F.mse_loss(recon, station_in) + l1_weight * z.abs().mean()


def _nb_terms(
    log_mu: torch.Tensor, r: torch.Tensor, targets: torch.Tensor
) -> tuple[torch.Tensor, torch.Tensor]:
    """Return (nb_log_p0, nb_nll) computed in numerically stable log-space."""
    log_r = torch.log(r)
    log_mu_plus_r = torch.logaddexp(log_r, log_mu)
    log_q = log_r - log_mu_plus_r
    log_omq = log_mu - log_mu_plus_r
    log_p0 = r * log_q
    nll = (
        torch.lgamma(r)
        + torch.lgamma(targets + 1.0)
        - torch.lgamma(targets + r)
        - log_p0
        - targets * log_omq
    )
    return log_p0, nll


def nb_loss_fn(model: nn.Module, raw_x: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Negative Binomial negative log-likelihood."""
    log_mu, r = model(raw_x)
    _, nll = _nb_terms(log_mu, r, targets)
    return nll.mean()


def zinb_loss_fn(model: nn.Module, raw_x: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Zero-Inflated Negative Binomial negative log-likelihood."""
    zero_logit, log_mu, r = model(raw_x)
    log_pi = F.logsigmoid(zero_logit)
    log_1m_pi = F.logsigmoid(-zero_logit)
    log_p0, nb_nll = _nb_terms(log_mu, r, targets)
    nll_zero = -torch.logaddexp(log_pi, log_1m_pi + log_p0)
    nll_pos = -log_1m_pi + nb_nll
    return torch.where(targets < 0.5, nll_zero, nll_pos).mean()


def l1_loss_fn(model: nn.Module, raw_x: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
    """Direct L1 (MAE) loss on unconstrained count-space predictions."""
    return F.l1_loss(model(raw_x), targets, reduction="mean")


def smooth_l1_loss_fn(
    model: nn.Module, raw_x: torch.Tensor, targets: torch.Tensor, *, beta: float
) -> torch.Tensor:
    """SmoothL1 (Huber) loss on unconstrained count-space predictions."""
    return F.smooth_l1_loss(model(raw_x), targets, beta=beta, reduction="mean")
