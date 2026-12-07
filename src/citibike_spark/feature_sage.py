"""SAGE global loss-based Shapley importance (Covert, Lundberg & Lee 2020), EXP-041.

For each explained validation row, a random order of the players (single
features, or groups of related features) is drawn. Players are added one at
a time; inputs not yet added take values from a fixed background sample of
train rows (marginal imputation), and the model output is averaged over the
background. A player's SAGE value is the mean drop in MAE when it is added.
The values of one row sum exactly to the MAE with no features minus the MAE
with all features.

Spark samples the rows and background, and ``mapInPandas`` tasks evaluate the
coalitions in large GPU batches with the same networks and boosters as the
scorer. The test split is never read.
"""

import argparse
import json
import os
from time import perf_counter

import numpy as np
from pyspark import StorageLevel
from pyspark.sql import functions as F
from pyspark.sql import types as T

from .feature_importance import (
    GROUPS,
    KEYS,
    MODEL_NAMES,
    REPORTS,
    boosters_from_raw,
    load_boosters,
)
from .model_grid import FEATURES, TARGETS
from .nn_eval import file_sha256
from .runtime import ROOT, bounded_rows, save_json, session
from .spark_gpu import (
    BOOTSTRAP_REPS,
    DATASET,
    SEED,
    _read,
    candidates,
    describe_candidates,
    load_networks,
    network_outputs,
    runtime_versions,
)

SPLIT = "validation"
EXPLAIN_PER_MILLION = 1800  # about 17,000 validation rows
BACKGROUND_ROWS = 128
CHUNK_ROWS = 256
PARTITIONS = 16
PLAYER_SETS = {
    "single": [(f,) for f in FEATURES],
    "group": [cols for name, cols in GROUPS.items() if not name.startswith("all_")],
}
PLAYER_NAMES = {
    "single": list(FEATURES),
    "group": [name for name in GROUPS if not name.startswith("all_")],
}


def coalition_loss(predict, x, y, background, mask):
    """MAE per row and model when only ``mask`` inputs come from the row.

    x: (R, d) rows; y: (R, targets); background: (B, d); mask: (R, d) bool.
    Returns {model: (R,) tensor}.
    """
    import torch

    rows, width = x.shape
    size = background.shape[0]
    filled = torch.where(mask[:, None, :], x[:, None, :], background[None, :, :])
    outputs = predict(filled.reshape(rows * size, width))
    return {
        name: (out.reshape(rows, size, -1).mean(dim=1) - y).abs().mean(dim=1)
        for name, out in outputs.items()
    }


def sage_chunk(predict, x, y, background, members, orders):
    """SAGE contributions for one chunk of rows.

    members: (P, d) bool player membership; orders: (R, P) player orders.
    Returns (contributions {model: (R, P)}, empty-coalition loss, full loss).
    """
    import torch

    rows = x.shape[0]
    mask = torch.zeros_like(x, dtype=torch.bool)
    previous = coalition_loss(predict, x, y, background, mask)
    empty = previous
    contrib = {name: torch.zeros(rows, members.shape[0], device=x.device) for name in previous}
    index = torch.arange(rows, device=x.device)
    for step in range(orders.shape[1]):
        player = orders[:, step]
        mask = mask | members[player]
        current = coalition_loss(predict, x, y, background, mask)
        for name in contrib:
            contrib[name][index, player] = (previous[name] - current[name]).float()
        previous = current
    return contrib, empty, previous


def _columns(names):
    out = ["n"]
    for setting, players in PLAYER_NAMES.items():
        for name in names:
            out += [f"{setting}__{name}__empty", f"{setting}__{name}__full"]
            out += [f"{setting}__{name}__{p}" for p in players]
    return out


def sage(spark):
    started = perf_counter()
    chosen = {name: candidates(SPLIT)[name] for name in MODEL_NAMES}
    networks = {n: (src, dec) for n, (kind, src, dec) in chosen.items() if kind == "nn"}
    booster_raw = {t: bytes(b.save_raw("json")) for t, b in load_boosters().items()}
    train = _read(spark, DATASET / "split=train")
    background_rows = bounded_rows(
        train.orderBy(F.xxhash64(*KEYS, F.lit(SEED + 7))).limit(BACKGROUND_ROWS).select(*FEATURES),
        BACKGROUND_ROWS,
    )
    background = np.array(
        [[np.nan if r[f] is None else r[f] for f in FEATURES] for r in background_rows],
        dtype=np.float32,
    )
    explain = (
        _read(spark, DATASET / f"split={SPLIT}")
        .where(F.pmod(F.xxhash64(*KEYS, F.lit(SEED + 11)), F.lit(1_000_000)) < EXPLAIN_PER_MILLION)
        .select(
            "forecast_date_ny",
            *FEATURES,
            *TARGETS,
            F.xxhash64(*KEYS, F.lit(SEED + 13)).alias("_seed"),
        )
        .repartition(PARTITIONS, "_seed")
        .persist(StorageLevel.DISK_ONLY)
    )
    explained = explain.count()
    shared = spark.sparkContext.broadcast(
        {"background": background, "boosters": booster_raw, "networks": networks}
    )
    names = list(chosen)
    columns = _columns(names)
    feature_index = {f: i for i, f in enumerate(FEATURES)}

    def explain_partition(batches):
        import pandas as pd
        import torch

        state = shared.value
        nets = load_networks(state["networks"])
        boosters = boosters_from_raw(state["boosters"])
        bg = torch.as_tensor(state["background"], device="cuda")

        def predict(x):
            out = {
                name: v.float() for name, v in network_outputs(nets, state["networks"], x).items()
            }
            host = x.cpu().numpy()
            out["xgboost_spark_gpu"] = torch.stack(
                [
                    torch.as_tensor(
                        boosters[t].inplace_predict(host, missing=np.nan), device="cuda"
                    )
                    for t in TARGETS
                ],
                dim=1,
            ).float()
            return out

        frame = pd.concat(list(batches), ignore_index=True)
        if frame.empty:
            return
        totals = {}
        for start in range(0, len(frame), CHUNK_ROWS):
            part = frame.iloc[start : start + CHUNK_ROWS]
            x = torch.as_tensor(part[list(FEATURES)].to_numpy(np.float32), device="cuda")
            y = torch.as_tensor(part[list(TARGETS)].to_numpy(np.float32), device="cuda")
            seeds = part["_seed"].to_numpy()
            values = {}
            for setting, players in PLAYER_SETS.items():
                members = torch.zeros(len(players), len(FEATURES), dtype=torch.bool, device="cuda")
                for p, cols in enumerate(players):
                    members[p, [feature_index[c] for c in cols]] = True
                orders = torch.as_tensor(
                    np.stack(
                        [
                            np.random.default_rng([abs(int(s)), len(players)]).permutation(
                                len(players)
                            )
                            for s in seeds
                        ]
                    ),
                    device="cuda",
                )
                with torch.inference_mode():
                    contrib, empty, full = sage_chunk(predict, x, y, bg, members, orders)
                for name in names:
                    values[f"{setting}__{name}__empty"] = empty[name].double().cpu().numpy()
                    values[f"{setting}__{name}__full"] = full[name].double().cpu().numpy()
                    block = contrib[name].double().cpu().numpy()
                    for p, player in enumerate(PLAYER_NAMES[setting]):
                        values[f"{setting}__{name}__{player}"] = block[:, p]
            for i, day in enumerate(part["forecast_date_ny"]):
                row = totals.setdefault(day, dict.fromkeys(columns, 0.0))
                row["n"] += 1
                for key, array in values.items():
                    row[key] += float(array[i])
        yield pd.DataFrame(
            [{"forecast_date_ny": day, **row} for day, row in totals.items()],
            columns=["forecast_date_ny", *columns],
        )

    schema = T.StructType(
        [T.StructField("forecast_date_ny", T.StringType())]
        + [T.StructField(c, T.DoubleType()) for c in columns]
    )
    parts = explain.mapInPandas(explain_partition, schema)
    per_date = bounded_rows(
        parts.groupBy("forecast_date_ny").agg(*(F.sum(c).alias(c) for c in columns)), 1000
    )
    explain.unpersist()
    report = {
        "experiment": "EXP-041",
        "split": SPLIT,
        "explained_rows": explained,
        "dates": len(per_date),
        "explain_sample": f"pmod(xxhash64(keys, 53), 1e6) < {EXPLAIN_PER_MILLION}",
        "background": f"{BACKGROUND_ROWS} train rows, lowest xxhash64(keys, 49)",
        "dataset_manifest_sha256": file_sha256(DATASET / "manifest.json"),
        "candidates": describe_candidates(chosen),
        "method": (
            "SAGE permutation estimator (Covert, Lundberg & Lee 2020) with marginal imputation from "
            "the background sample; loss = absolute error averaged over departures and arrivals, "
            "applied to the background-averaged model output. One random player order per row."
        ),
        "players": {s: PLAYER_NAMES[s] for s in PLAYER_SETS},
        "group_members": {name: list(GROUPS[name]) for name in PLAYER_NAMES["group"]},
        "uncertainty": f"{BOOTSTRAP_REPS} bootstrap resamples of whole forecast dates, seed {SEED}",
        "results": summarize(per_date, names),
        "seconds": round(perf_counter() - started, 1),
        "runtime": runtime_versions(spark),
    }
    save_json(REPORTS / "exp041_sage.json", report)
    return {"explained_rows": explained, "seconds": report["seconds"]}


def summarize(per_date, names, reps=BOOTSTRAP_REPS, seed=SEED):
    """Mean SAGE value per player with a date-clustered 95% interval."""
    n = np.array([r["n"] for r in per_date])
    draws = np.random.default_rng(seed).integers(0, len(n), size=(reps, len(n)))
    total_rows = n[draws].sum(axis=1)

    def estimate(key):
        values = np.array([r[key] for r in per_date])
        boot = values[draws].sum(axis=1) / total_rows
        low, high = np.percentile(boot, [2.5, 97.5])
        return {"value": float(values.sum() / n.sum()), "ci95": [float(low), float(high)]}

    out = {}
    for setting, players in PLAYER_NAMES.items():
        out[setting] = {}
        for name in names:
            empty = estimate(f"{setting}__{name}__empty")
            full = estimate(f"{setting}__{name}__full")
            values = {p: estimate(f"{setting}__{name}__{p}") for p in players}
            explained = sum(v["value"] for v in values.values())
            out[setting][name] = {
                "mae_no_features": empty["value"],
                "mae_all_features": full["value"],
                "sum_of_values": explained,
                "efficiency_gap": explained - (empty["value"] - full["value"]),
                "values": dict(sorted(values.items(), key=lambda kv: -kv[1]["value"])),
            }
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    os.environ["PYTHONPATH"] = os.pathsep.join(
        filter(None, (str(ROOT / "src"), os.environ.get("PYTHONPATH")))
    )
    spark = session(threads=args.threads, gpu=True, python_daemon=False)
    print(json.dumps(sage(spark), indent=2, default=str), flush=True)


if __name__ == "__main__":
    main()
