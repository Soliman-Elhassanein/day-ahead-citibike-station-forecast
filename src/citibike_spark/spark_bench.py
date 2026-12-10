"""Spark runtime benchmarks of pipeline-shaped jobs on v006 train subsets.

Two experiments, both CPU-only Spark, both reading only the v006 train split
(the validation and test splits are never read):

* ``scaling`` (EXP-043): how the three pipeline-shaped jobs scale with input
  rows and with executor threads. The data arm reads the first k of the 64
  hash-shuffled train shards (written by xxhash64 of station, date and hour),
  so every subset is a uniform row mix that really scales the physical scan.
  The thread arm varies ``local[N]`` threads on a fixed subset.
* ``partitions`` (EXP-044): shuffle behavior on one fixed subset: the
  ``spark.sql.shuffle.partitions`` sweep with adaptive execution off, adaptive
  execution on at the pipeline default, and the export shard-count sweep.

The jobs mirror the real pipeline shapes:

* ``scan``: read the selected shards and sum the two target columns (a
  two-column scan; a bare ``count()`` would only read Parquet footers).
* ``aggregate``: groupBy station and hour with six aggregates, then count the
  groups (the station-history aggregation shape; a full shuffle).
* ``shuffle_write``: hash-ordered repartition, sortWithinPartitions and
  Parquet write (the v006 export step).

Each configuration runs one unmeasured warmup and ``--reps`` measured runs.
Wall time comes from perf_counter. Stage evidence (task counts, shuffle
bytes, spill, executor-run-time spread) is parsed from the session event log,
which is written uncompressed under the Spark cache directory, outside the
repository. Reports are incremental: a rerun skips configurations already
recorded.
"""

import argparse
import json
import math
import os
import shutil
import time
from pathlib import Path
from statistics import median
from time import perf_counter

from pyspark.sql import functions as F

from .nn_eval import file_sha256
from .runtime import ROOT, save_json, session
from .spark_gpu import DATASET, SEED, SHARDS, runtime_versions

TRAIN = DATASET / "split=train"
REPORTS = ROOT / "reports" / "spark_bench"
WRITES = ROOT / "data" / "interim" / "spark_bench" / "writes"
JOBS = ("scan", "aggregate", "shuffle_write")


def _train_shards(count, root=TRAIN):
    """First ``count`` of the 64 hash-shuffled train shards, by sorted name.

    The v006 writer hashed every row before writing, so any subset of shards
    is a uniform row mix: station, date and hour keep their proportions.
    """
    files = sorted(path for path in Path(root).glob("*.parquet") if path.is_file())
    if count > len(files):
        raise ValueError(f"asked for {count} shards, {len(files)} available in {root}")
    return files[:count]


def _scratch_root():
    """Event-log scratch root: the Spark cache area, outside the repository."""
    base = Path(
        os.environ.get("CITIBIKE_SPARK_LOCAL_DIR", str(Path.home() / ".cache/citibike-spark"))
    )
    return base / "bench-events"


def _aggregates():
    """Station-hour aggregates (built lazily: column expressions need a session)."""
    return (
        F.count(F.lit(1)).alias("rows"),
        F.avg("departures").alias("departures_mean"),
        F.stddev("departures").alias("departures_sd"),
        F.sum("departures").alias("departures_total"),
        F.avg("arrivals").alias("arrivals_mean"),
        F.stddev("arrivals").alias("arrivals_sd"),
        F.sum("arrivals").alias("arrivals_total"),
    )


def _event_files(event_dir):
    """Spark 4 event logs are directories holding ``events_N_<app>`` files."""
    files = []
    for path in sorted(Path(event_dir).rglob("events*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        if path.suffix in {".zstd", ".lz4", ".gz", ".snappy"}:
            raise ValueError(f"compressed event log {path.name}: set spark.eventLog.compress=false")
        files.append(path)
    return files


def stage_metrics(event_dir, start_ms, end_ms):
    """Aggregate event-log stage and task metrics for one measured window.

    A stage belongs to the window when Spark submitted it inside
    [start_ms, end_ms]. The window is exact: the warmup's stages are excluded
    because they submit before the window opens, and Python and JVM clocks
    are the same system clock.
    """
    stage_tasks = {}
    for path in _event_files(event_dir):
        with path.open() as handle:
            for line in handle:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue  # the last line may still be writing
                if event.get("Event") != "SparkListenerStageCompleted":
                    continue
                info = event["Stage Info"]
                if start_ms <= info["Submission Time"] <= end_ms:
                    stage_tasks[info["Stage ID"]] = info["Number of Tasks"]
    if not stage_tasks:
        return []
    totals = {
        sid: {
            "stage_id": sid,
            "tasks": tasks,
            "shuffle_read_bytes": 0,
            "shuffle_write_bytes": 0,
            "memory_bytes_spilled": 0,
            "disk_bytes_spilled": 0,
            "executor_run_ms": [],
        }
        for sid, tasks in stage_tasks.items()
    }
    for path in _event_files(event_dir):
        with path.open() as handle:
            for line in handle:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if event.get("Event") != "SparkListenerTaskEnd":
                    continue
                total = totals.get(event["Stage ID"])
                if total is None:
                    continue
                metrics = event.get("Task Metrics") or {}
                read = metrics.get("Shuffle Read Metrics") or {}
                write = metrics.get("Shuffle Write Metrics") or {}
                total["shuffle_read_bytes"] += read.get("Remote Bytes Read", 0) + read.get(
                    "Local Bytes Read", 0
                )
                total["shuffle_write_bytes"] += write.get("Shuffle Bytes Written", 0)
                total["memory_bytes_spilled"] += metrics.get("Memory Bytes Spilled", 0)
                total["disk_bytes_spilled"] += metrics.get("Disk Bytes Spilled", 0)
                total["executor_run_ms"].append(metrics.get("Executor Run Time", 0))
    stages = []
    for total in totals.values():
        run_ms = sorted(total.pop("executor_run_ms"))
        stages.append(
            {
                **total,
                "executor_run_ms_p50": round(median(run_ms)) if run_ms else 0,
                "executor_run_ms_max": max(run_ms) if run_ms else 0,
            }
        )
    return sorted(stages, key=lambda stage: stage["stage_id"])


def bench_session(name, threads, memory, event_root, aqe=True, shuffle_partitions=192):
    """Start the shared runtime session with an event log for measurement."""
    event_dir = event_root / f"{name}-{int(time.time())}"
    event_dir.mkdir(parents=True, exist_ok=True)
    spark = session(
        threads=threads,
        memory=memory,
        configs={
            "spark.eventLog.enabled": "true",
            "spark.eventLog.dir": str(event_dir),
            "spark.eventLog.compress": "false",
        },
    )
    spark.conf.set("spark.sql.shuffle.partitions", str(shuffle_partitions))
    spark.conf.set("spark.sql.adaptive.enabled", "true" if aqe else "false")
    return spark, event_dir


def job_runner(spark, paths, kind, target=None, shards=SHARDS["train"]):
    """Build one measured job; each call re-reads and returns its own outputs."""

    def run():
        frame = spark.read.parquet(*(str(path) for path in paths))
        if kind == "scan":
            row = (
                frame.agg(
                    F.count(F.lit(1)).alias("rows"),
                    F.sum("departures").alias("departures_total"),
                    F.sum("arrivals").alias("arrivals_total"),
                )
                .first()
                .asDict()
            )
            return {"rows": row["rows"]}
        if kind == "aggregate":
            groups = frame.groupBy("station_id", "target_hour_ny").agg(*_aggregates())
            return {"groups": groups.count()}
        order = F.xxhash64("station_id", "forecast_date_ny", "target_hour_ny", F.lit(SEED))
        (
            frame.select("*", order.alias("_order"))
            .repartition(shards, "_order")
            .sortWithinPartitions("_order")
            .drop("_order")
            .write.mode("overwrite")
            .parquet(str(target))
        )
        files, written = _dir_stats(target)
        return {"files": files, "bytes": written}

    return run


def _dir_stats(path):
    """Count written Parquet part files and their bytes (skip _SUCCESS and checksums)."""
    files = [p for p in Path(path).rglob("part-*") if p.is_file()]
    return len(files), sum(p.stat().st_size for p in files)


def _run_config(spark, event_dir, config_id, paths, kinds, reps, shards=SHARDS["train"]):
    """Run one warmup and ``reps`` measured runs per job, with stage evidence."""
    runs = {}
    for kind in kinds:
        runs[kind] = []
        for rep in range(reps + 1):
            target = WRITES / f"{config_id.replace(':', '-').replace('=', '-')}-{kind}-rep{rep}"
            job = job_runner(spark, paths, kind, target=target, shards=shards)
            started = perf_counter()
            start_epoch = time.time()
            info = job()
            seconds = perf_counter() - started
            end_epoch = time.time()
            if rep == 0:
                shutil.rmtree(target, ignore_errors=True)
                continue  # warmup: JVM warm, page cache filled
            stages = stage_metrics(event_dir, start_epoch * 1000, end_epoch * 1000)
            runs[kind].append(
                {
                    "seconds": round(seconds, 3),
                    **{key: value for key, value in info.items()},
                    "stages": stages,
                }
            )
            shutil.rmtree(target, ignore_errors=True)  # cleanup stays unmeasured
    return runs


def _load_report(path, header):
    path = Path(path)
    if path.exists():
        report = json.loads(path.read_text())
        report.update({key: value for key, value in header.items() if key not in report})
    else:
        report = {"runs": {}, **header}
    return report


def _manifest_rows():
    manifest = json.loads((DATASET / "manifest.json").read_text())
    return next(row["rows"] for row in manifest["splits"] if row["split"] == "train")


def _check_full_rows(report):
    """The full-split scan must match the v006 manifest row count."""
    expected = report["dataset"]["train_rows"]
    for entry in report["runs"].values():
        if entry.get("arm") != "data_scaling":
            continue
        if entry.get("input_shards") != SHARDS["train"]:
            continue
        counted = entry["runs"]["scan"][0]["rows"]
        if counted != expected:
            raise ValueError(f"full train scan counted {counted} rows, manifest says {expected}")


def _medians(entry):
    return {
        kind: round(median(run["seconds"] for run in runs), 3)
        for kind, runs in entry["runs"].items()
    }


def _log_log_slope(points):
    """Slope of log(seconds) on log(rows); near 1 means time grows with rows."""
    if len(points) < 2:
        return None
    xs = [math.log(point[0]) for point in points]
    ys = [math.log(point[1]) for point in points]
    mean_x = sum(xs) / len(points)
    mean_y = sum(ys) / len(points)
    var_x = sum((x - mean_x) ** 2 for x in xs)
    if var_x == 0:
        return None
    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True))
    return round(cov / var_x, 3)


def _scaling_summary(report):
    summary = {"data_scaling": [], "thread_scaling": []}
    data = sorted(
        (e for e in report["runs"].values() if e.get("arm") == "data_scaling"),
        key=lambda e: e["input_shards"],
    )
    for entry in data:
        rows = entry["runs"]["scan"][0]["rows"]
        medians = _medians(entry)
        summary["data_scaling"].append(
            {
                **{key: value for key, value in entry.items() if key != "runs"},
                "rows": rows,
                "median_seconds": medians,
                "rows_per_second": {
                    kind: round(rows / seconds, 1) for kind, seconds in medians.items()
                },
            }
        )
    slopes = {}
    for kind in JOBS:
        points = [
            (item["rows"], item["median_seconds"][kind])
            for item in summary["data_scaling"]
            if kind in item["median_seconds"]
        ]
        slope = _log_log_slope([(x, y) for x, y in points if y])
        if slope is not None:
            slopes[kind] = slope
    if slopes:
        summary["seconds_vs_rows_slope"] = slopes
    threads = sorted(
        (e for e in report["runs"].values() if e.get("arm") == "thread_scaling"),
        key=lambda e: e["threads"],
    )
    if threads:
        base_seconds = _medians(threads[0])
        base_threads = threads[0]["threads"]
        for entry in threads:
            medians = _medians(entry)
            speedup = {
                kind: round(base_seconds[kind] / seconds, 3)
                for kind, seconds in medians.items()
                if base_seconds.get(kind)
            }
            summary["thread_scaling"].append(
                {
                    **{key: value for key, value in entry.items() if key != "runs"},
                    "median_seconds": medians,
                    "speedup_vs_min_threads": speedup,
                    "parallel_efficiency": {
                        kind: round(value * base_threads / entry["threads"], 3)
                        for kind, value in speedup.items()
                    },
                }
            )
    return summary


def _shuffle_stage(run):
    """The stage that carried the shuffle: the one reading the most bytes."""
    if not run["stages"]:
        return None
    return max(run["stages"], key=lambda stage: stage["shuffle_read_bytes"])


def _agg_run_rows(entry):
    rows = []
    for run in entry["runs"]["aggregate"]:
        stage = _shuffle_stage(run)
        rows.append(
            {
                "seconds": run["seconds"],
                "groups": run["groups"],
                "shuffle_stage_tasks": stage["tasks"] if stage else None,
                "shuffle_read_bytes": stage["shuffle_read_bytes"] if stage else None,
                "memory_bytes_spilled": sum(s["memory_bytes_spilled"] for s in run["stages"]),
                "disk_bytes_spilled": sum(s["disk_bytes_spilled"] for s in run["stages"]),
                "executor_run_ms_p50": stage["executor_run_ms_p50"] if stage else None,
                "executor_run_ms_max": stage["executor_run_ms_max"] if stage else None,
            }
        )
    return rows


def _partitions_summary(report):
    summary = {"shuffle_partitions": [], "adaptive": [], "write_shards": []}
    sweep = sorted(
        (e for e in report["runs"].values() if e.get("arm") == "shuffle_partitions"),
        key=lambda e: e["shuffle_partitions"],
    )
    for entry in sweep:
        summary["shuffle_partitions"].append(
            {
                **{key: value for key, value in entry.items() if key != "runs"},
                "runs": _agg_run_rows(entry),
            }
        )
    for entry in sorted(
        (e for e in report["runs"].values() if e.get("arm") == "adaptive"),
        key=lambda e: e["config_id"],
    ):
        summary["adaptive"].append(
            {
                **{key: value for key, value in entry.items() if key != "runs"},
                "runs": _agg_run_rows(entry),
            }
        )
    for entry in sorted(
        (e for e in report["runs"].values() if e.get("arm") == "write_shards"),
        key=lambda e: e["shards"],
    ):
        summary["write_shards"].append(
            {
                **{key: value for key, value in entry.items() if key != "runs"},
                "median_seconds": _medians(entry),
                "files": entry["runs"]["shuffle_write"][0]["files"],
                "bytes": entry["runs"]["shuffle_write"][0]["bytes"],
            }
        )
    return summary


def _run_arm(report, spark, events, config_id, kinds, paths, reps, extra, shards=None):
    runs = _run_config(
        spark,
        events,
        config_id,
        paths,
        kinds,
        reps,
        shards=shards or SHARDS["train"],
    )
    report["runs"][config_id] = {"config_id": config_id, "runs": runs, **extra}
    print(
        f"[bench] {config_id} done:"
        + " ".join(
            f"{kind}={round(median(run['seconds'] for run in runs[kind]), 2)}s" for kind in kinds
        ),
        flush=True,
    )


def run_scaling(args):
    header = {
        "experiment": "EXP-043",
        "purpose": "Scalability of pipeline-shaped Spark jobs with input rows and executor threads",
        "dataset": {
            "path": str(TRAIN.relative_to(ROOT)),
            "train_rows": _manifest_rows(),
            "train_shards": SHARDS["train"],
            "manifest_sha256": file_sha256(DATASET / "manifest.json"),
        },
        "subset_rule": (
            "first k of the 64 hash-shuffled v006 train shards; every subset is a uniform row mix"
        ),
        "jobs": {
            "scan": "read the selected shards, sum departures and arrivals (two-column scan)",
            "aggregate": "groupBy station and hour, six aggregates, count groups",
            "shuffle_write": (
                f"repartition to {SHARDS['train']} hash-ordered shards, sort, write Parquet"
            ),
        },
        "repetitions": f"one unmeasured warmup plus {args.reps} measured runs per configuration",
    }
    report = _load_report(args.report, header)
    event_root = _scratch_root()
    spark = None
    events = None
    try:
        for count in args.shard_counts:
            config_id = f"data:k={count}"
            if config_id in report["runs"]:
                continue
            if spark is None:
                spark, events = bench_session("scaling-data", args.threads, args.memory, event_root)
                report.setdefault("runtime", runtime_versions(spark))
            _run_arm(
                report,
                spark,
                events,
                config_id,
                JOBS,
                _train_shards(count),
                args.reps,
                {"arm": "data_scaling", "input_shards": count, "threads": args.threads},
            )
            save_json(args.report, report)
        if spark is not None:
            spark.stop()
            spark, events = None, None
        for threads in args.thread_list:
            config_id = f"threads:t={threads}"
            if config_id in report["runs"]:
                continue
            spark, events = bench_session(
                f"scaling-threads-{threads}", threads, args.memory, event_root
            )
            report.setdefault("runtime", runtime_versions(spark))
            _run_arm(
                report,
                spark,
                events,
                config_id,
                JOBS,
                _train_shards(args.thread_shards),
                args.reps,
                {
                    "arm": "thread_scaling",
                    "input_shards": args.thread_shards,
                    "threads": threads,
                },
            )
            save_json(args.report, report)
            spark.stop()
            spark, events = None, None
    finally:
        if spark is not None:
            spark.stop()
    _check_full_rows(report)
    report["summary"] = _scaling_summary(report)
    save_json(args.report, report)
    return report


def run_partitions(args):
    paths = _train_shards(args.input_shards)
    header = {
        "experiment": "EXP-044",
        "purpose": "Shuffle and partition behavior of pipeline-shaped Spark jobs on one subset",
        "dataset": {
            "path": str(TRAIN.relative_to(ROOT)),
            "train_rows": _manifest_rows(),
            "train_shards": SHARDS["train"],
            "manifest_sha256": file_sha256(DATASET / "manifest.json"),
        },
        "subset_rule": (
            f"first {args.input_shards} of the 64 hash-shuffled v006 train shards (uniform row mix)"
        ),
        "repetitions": f"one unmeasured warmup plus {args.reps} measured runs per configuration",
    }
    report = _load_report(args.report, header)
    event_root = _scratch_root()
    spark, events = bench_session("partitions", args.threads, args.memory, event_root)
    try:
        report.setdefault("runtime", runtime_versions(spark))
        if "sample_rows" not in report["dataset"]:
            scanned = job_runner(spark, paths, "scan")()
            report["dataset"]["sample_rows"] = scanned["rows"]
            save_json(args.report, report)
        spark.conf.set("spark.sql.adaptive.enabled", "false")
        for partitions in args.sweep:
            config_id = f"shuffle:p={partitions}"
            if config_id in report["runs"]:
                continue
            spark.conf.set("spark.sql.shuffle.partitions", str(partitions))
            _run_arm(
                report,
                spark,
                events,
                config_id,
                ("aggregate",),
                paths,
                args.reps,
                {"arm": "shuffle_partitions", "shuffle_partitions": partitions, "adaptive": False},
            )
            save_json(args.report, report)
        spark.conf.set("spark.sql.shuffle.partitions", str(args.aqe_partitions))
        for aqe in (True, False):
            config_id = f"adaptive:p={args.aqe_partitions}:aqe={'on' if aqe else 'off'}"
            if config_id in report["runs"]:
                continue
            spark.conf.set("spark.sql.adaptive.enabled", "true" if aqe else "false")
            _run_arm(
                report,
                spark,
                events,
                config_id,
                ("aggregate",),
                paths,
                args.reps,
                {"arm": "adaptive", "shuffle_partitions": args.aqe_partitions, "adaptive": aqe},
            )
            save_json(args.report, report)
        spark.conf.set("spark.sql.adaptive.enabled", "true")
        for shards in args.shards:
            config_id = f"shards:n={shards}"
            if config_id in report["runs"]:
                continue
            _run_arm(
                report,
                spark,
                events,
                config_id,
                ("shuffle_write",),
                paths,
                args.reps,
                {"arm": "write_shards", "shards": shards, "adaptive": True},
                shards=shards,
            )
            save_json(args.report, report)
    finally:
        spark.stop()
    report["summary"] = _partitions_summary(report)
    save_json(args.report, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    scaling = commands.add_parser("scaling", help="EXP-043: input rows and thread scaling")
    scaling.add_argument("--threads", type=int, default=24)
    scaling.add_argument("--thread-list", type=int, nargs="+", default=[4, 8, 16, 24])
    scaling.add_argument("--shard-counts", type=int, nargs="+", default=[1, 4, 16, 64])
    scaling.add_argument("--thread-shards", type=int, default=16)
    scaling.add_argument("--memory", default="28g")
    scaling.add_argument("--reps", type=int, default=3)
    scaling.add_argument("--report", default=str(REPORTS / "scaling.json"))
    scaling.set_defaults(run=run_scaling)

    partitions = commands.add_parser("partitions", help="EXP-044: shuffle and partition sweep")
    partitions.add_argument("--threads", type=int, default=24)
    partitions.add_argument("--memory", default="28g")
    partitions.add_argument("--input-shards", type=int, default=16)
    partitions.add_argument("--sweep", type=int, nargs="+", default=[4, 12, 24, 48, 96, 192, 384])
    partitions.add_argument("--aqe-partitions", type=int, default=192)
    partitions.add_argument("--shards", type=int, nargs="+", default=[8, 32, 64, 128, 256])
    partitions.add_argument("--reps", type=int, default=3)
    partitions.add_argument("--report", default=str(REPORTS / "shuffle_partitioning.json"))
    partitions.set_defaults(run=run_partitions)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
