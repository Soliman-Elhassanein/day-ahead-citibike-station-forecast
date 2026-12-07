"""Figures for the feature-importance study (EXP-037..042), from the saved JSON reports.

Reads only small aggregate reports; no Spark, no model scoring.
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .runtime import ROOT

REPORTS = ROOT / "reports/modeling/feature_importance"
FIGURES = REPORTS / "figures"
MODELS = {
    "spark_trackB_nb_median": ("Track B (NB median)", "#257de0"),
    "spark_trackA_ensemble": ("Track A (Poisson ensemble)", "#f47230"),
    "xgboost_spark_gpu": ("XGBoost", "#00b894"),
}
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def _load(name):
    path = REPORTS / name
    return json.loads(path.read_text()) if path.exists() else None


def _style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _bars(ax, labels, values, title):
    """Grouped horizontal bars, one colour per model, on a symmetric-log axis."""
    y = np.arange(len(labels))
    height = 0.26
    for k, (name, (label, color)) in enumerate(MODELS.items()):
        ax.barh(
            y + (k - 1) * height,
            [values[f][name] for f in labels],
            height=height - 0.03,
            color=color,
            label=label,
        )
    ax.set_yticks(y, labels, fontsize=8, color=TEXT)
    ax.invert_yaxis()
    _symlog(ax)
    ax.set_title(title, fontsize=10, color=TEXT, loc="left")
    _style(ax)


def _symlog(ax):
    """Symmetric-log axis with fixed, non-overlapping ticks."""
    ax.set_xscale("symlog", linthresh=0.005)
    ticks = [-0.01, 0, 0.01, 0.1, 1, 3]
    low, high = ax.get_xlim()
    shown = [t for t in ticks if min(low, -0.01) <= t <= max(high, 0.1)]
    ax.set_xticks(shown, [f"{t:g}" for t in shown])
    ax.set_xlim(min(low, -0.012), high)
    ax.axvline(0, color=MUTED, linewidth=0.8)


def permutation_vs_conditional():
    marginal, conditional = (
        _load("exp037_permutation_importance.json"),
        _load("exp038_conditional_importance.json"),
    )
    if not (marginal and conditional):
        return None
    features = list(conditional["results"])
    features.sort(
        key=lambda f: -marginal["results"][f]["models"]["spark_trackB_nb_median"]["mae_rise"]
    )

    def values(report):
        return {
            f: {m: report["results"][f]["models"][m]["mae_rise"] for m in MODELS} for f in features
        }

    fig, axes = plt.subplots(1, 2, figsize=(12, 6.5), sharey=True)
    _bars(axes[0], features, values(marginal), "Marginal permutation (EXP-037)")
    _bars(axes[1], features, values(conditional), "Conditional permutation (EXP-038)")
    for ax in axes:
        ax.set_xlabel(
            "Rise in validation MAE (trips per station-hour, symlog)", fontsize=8, color=MUTED
        )
    axes[0].legend(frameon=False, fontsize=8, loc="upper right")
    fig.suptitle(
        "Feature importance: shuffling a feature on its own vs. only its unique part",
        fontsize=11,
        color=TEXT,
        x=0.01,
        ha="left",
    )
    fig.tight_layout()
    return _save(fig, "permutation_vs_conditional.png")


def ale_curves():
    report = _load("exp040_ale.json")
    if not report:
        return None
    shown = [
        "departures_mean_4w",
        "arrivals_mean_4w",
        "departures_variance_4w",
        "arrivals_variance_4w",
        "target_hour_ny",
        "day_of_week",
        "month",
        "days_until_next_holiday",
        "days_until_next_summer_break",
        "days_until_next_small_break",
        "days_until_next_medium_break",
        "days_until_next_large_break",
    ]
    fig, axes = plt.subplots(3, 4, figsize=(14, 9))
    for ax, feature in zip(axes.ravel(), shown, strict=True):
        curve = report["curves"][feature]
        edges = np.array(curve["edges"])
        # Drop the open-ended top bin of quantile-binned inputs so the body is readable.
        keep = len(edges) - 1 if len(edges) > 13 and feature.endswith("_4w") else len(edges)
        for name, (label, color) in MODELS.items():
            series = curve["ale"][name]
            mean = (
                np.array(series["departures"]["values"]) + np.array(series["arrivals"]["values"])
            ) / 2
            ax.plot(
                edges[:keep],
                mean[:keep],
                color=color,
                linewidth=2,
                label=label,
                marker="o",
                markersize=3,
            )
        ax.axhline(0, color=MUTED, linewidth=0.6)
        ax.set_title(feature, fontsize=9, color=TEXT, loc="left")
        _style(ax)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
    axes[0, 0].legend(frameon=False, fontsize=7)
    fig.suptitle(
        "Accumulated local effects (EXP-040): change in predicted trips per station-hour, "
        "mean of departures and arrivals",
        fontsize=11,
        color=TEXT,
        x=0.01,
        ha="left",
    )
    fig.tight_layout()
    return _save(fig, "ale_curves.png")


def regime_heatmap():
    report = _load("exp042_regime_stability.json")
    if not report:
        return None
    regimes = [
        "all",
        "federal_holiday",
        "school_or_summer_break",
        "weekend",
        "regular_weekday",
        "rush_hours",
        "night_0_5",
    ]
    passes = [
        "target_hour_ny",
        "month",
        "weekday_and_weekend",
        "federal_holidays",
        "school_breaks",
        "summer_break",
        "all_calendar",
    ]
    model = "spark_trackB_nb_median"
    grid = np.array(
        [[report["regimes"][r]["results"][p][model]["mae_rise"] for p in passes] for r in regimes]
    )
    fig, ax = plt.subplots(figsize=(10, 4.5))
    image = ax.imshow(np.clip(grid, 0, None), cmap="Blues", aspect="auto")
    for i in range(len(regimes)):
        for j in range(len(passes)):
            value = grid[i, j]
            ax.text(
                j,
                i,
                f"{value:+.3f}",
                ha="center",
                va="center",
                fontsize=8,
                color="white" if value > 0.6 * grid.max() else TEXT,
            )
    dates = [report["regimes"][r]["dates"] for r in regimes]
    ax.set_yticks(
        range(len(regimes)),
        [f"{r} ({d} dates)" for r, d in zip(regimes, dates, strict=True)],
        fontsize=8,
    )
    ax.set_xticks(range(len(passes)), passes, fontsize=8, rotation=20, ha="right")
    ax.tick_params(colors=TEXT)
    for spine in ax.spines.values():
        spine.set_visible(False)
    bar = fig.colorbar(image, ax=ax, fraction=0.03)
    bar.set_label("Rise in MAE (Track B)", fontsize=8, color=MUTED)
    ax.set_title(
        "Calendar-feature importance by regime, Track B (EXP-042)",
        fontsize=11,
        color=TEXT,
        loc="left",
    )
    fig.tight_layout()
    return _save(fig, "regime_heatmap.png")


def sage_bars():
    report = _load("exp041_sage.json")
    if not report:
        return None
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    for ax, setting in zip(axes, ("group", "single"), strict=True):
        results = report["results"][setting]
        players = list(results["spark_trackB_nb_median"]["values"])
        values = {p: {m: results[m]["values"][p]["value"] for m in MODELS} for p in players}
        _bars(ax, players, values, f"SAGE values, {setting} players (EXP-041)")
        ax.set_xlabel(
            "MAE reduction credited (trips per station-hour, symlog)", fontsize=8, color=MUTED
        )
    axes[0].legend(frameon=False, fontsize=8, loc="lower right")
    fig.tight_layout()
    return _save(fig, "sage_values.png")


def loco_bars():
    report = _load("exp039_loco_importance.json")
    if not report:
        return None
    names = {
        "nb_seed_mean": ("Track B (NB, mean of 2 seeds)", "#257de0"),
        "xgboost": ("XGBoost", "#00b894"),
    }
    groups = list(report["results"])
    groups.sort(key=lambda g: -report["results"][g]["nb_seed_mean"]["mae_rise"])
    fig, ax = plt.subplots(figsize=(9, 5))
    y = np.arange(len(groups))
    for k, (name, (label, color)) in enumerate(names.items()):
        rise = np.array([report["results"][g][name]["mae_rise"] for g in groups])
        low = np.array([report["results"][g][name]["mae_rise_ci95"]["low"] for g in groups])
        high = np.array([report["results"][g][name]["mae_rise_ci95"]["high"] for g in groups])
        ax.barh(y + (k - 0.5) * 0.38, rise, height=0.34, color=color, label=label)
        ax.errorbar(
            rise,
            y + (k - 0.5) * 0.38,
            xerr=[rise - low, high - rise],
            fmt="none",
            ecolor=TEXT,
            elinewidth=0.8,
        )
    ax.set_yticks(y, groups, fontsize=8, color=TEXT)
    ax.invert_yaxis()
    _symlog(ax)
    seed = report["seed_noise"]
    noise = abs(seed["mae_rise"])
    ax.axvspan(-noise, noise, color=GRID, zorder=0)
    ax.set_xlabel(
        "MAE after retraining without the group minus full model (symlog)", fontsize=8, color=MUTED
    )
    ax.set_title(
        "Drop-group retraining (EXP-039); grey band = ± the gap between two seeds of the full model",
        fontsize=10,
        color=TEXT,
        loc="left",
    )
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    _style(ax)
    fig.tight_layout()
    return _save(fig, "loco_retraining.png")


def _save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / name
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)
    return path


def main():
    for make in (permutation_vs_conditional, ale_curves, regime_heatmap, sage_bars, loco_bars):
        path = make()
        print(f"{make.__name__}: {path.relative_to(ROOT) if path else 'report missing, skipped'}")


if __name__ == "__main__":
    main()
