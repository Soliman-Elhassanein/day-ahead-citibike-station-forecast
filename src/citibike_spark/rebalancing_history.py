"""Measure candidate rebalancing changes over every annual station source."""

import argparse
import json

from pyspark import StorageLevel
from pyspark.sql import Observation, Window
from pyspark.sql import functions as F

from .rebalancing import (
    BOUNDARY_SECONDS,
    CANDIDATE_THRESHOLD,
    COUNTS,
    NY,
    THRESHOLDS,
    screen_intervals,
    station_matches,
    station_snapshots,
    trip_events,
)
from .runtime import OUTPUT, ROOT, bounded_rows, save_json, session

REPORT = ROOT / "reports/spark_eda/rebalancing_history.json"
WORK = OUTPUT / "rebalancing_history"
KEYS = ["month", "station_id"]


def local_month():
    return F.date_format(F.from_utc_timestamp("time", NY), "yyyy-MM")


def station_jumps(status, observation):
    """Retain all poll barriers; materialize only sizeable observed changes."""
    state = F.struct(*COUNTS, "reported", "open")
    polls = (
        status.groupBy(*KEYS, "time")
        .agg(
            F.min(state).alias("state"),
            F.max(state).alias("max_state"),
        )
        .withColumn("unique_state", F.col("state") == F.col("max_state"))
        .drop("max_state")
    )
    window = Window.partitionBy(*KEYS).orderBy("time")
    for name in ("state", "time", "unique_state"):
        polls = polls.withColumn("prev_" + name, F.lag(name).over(window))
    intervals = (
        polls.where(F.col("prev_time").isNotNull())
        .withColumn("seconds", F.col("time").cast("double") - F.col("prev_time").cast("double"))
        .withColumn("bike_change", F.col("state.bikes") - F.col("prev_state.bikes"))
        .withColumn("dock_change", F.col("state.docks") - F.col("prev_state.docks"))
    )
    local_time = F.from_utc_timestamp("time", NY)
    # New York DST only changes in March and November. Omit entire transition
    # dates so naive trip clocks are unambiguous.
    month = F.month(local_time)
    day = F.dayofmonth(local_time)
    sunday = F.dayofweek(local_time) == 1
    dst_day = sunday & (((month == 3) & day.between(8, 14)) | ((month == 11) & (day <= 7)))
    local_prev = F.from_utc_timestamp("prev_time", NY)
    month_start = F.date_trunc("month", local_time)
    next_month = F.add_months(F.to_date(month_start), 1).cast("timestamp")
    safe = (
        ~dst_day
        & (F.to_date(local_time) == F.to_date(local_prev))
        & ((local_prev.cast("long") - month_start.cast("long")) > BOUNDARY_SECONDS)
        & ((next_month.cast("long") - local_time.cast("long")) > BOUNDARY_SECONDS)
    )
    screened = screen_intervals(intervals).withColumn("eligible", F.col("eligible") & safe)
    return (
        screened.observe(
            observation,
            F.count("*").alias("intervals"),
            F.count_if("eligible").alias("eligible_intervals"),
        )
        .where("eligible")
        .where(F.abs("bike_change") >= min(THRESHOLDS))
        .drop("eligible", "unique_state", "prev_unique_state")
    )


def add_trip_counts(jumps, events):
    """Count exact endpoints using minute buckets to prune the interval join."""
    delta = F.expr(f"INTERVAL {BOUNDARY_SECONDS} SECONDS")
    candidates = jumps.withColumn(
        "minute",
        F.explode(
            F.sequence(
                F.date_trunc("minute", F.col("prev_time") - delta),
                F.date_trunc("minute", F.col("time") + delta),
                F.expr("INTERVAL 1 MINUTE"),
            )
        ),
    )
    endpoints = events.select(
        *KEYS,
        F.date_trunc("minute", "time").alias("minute"),
        F.col("time").alias("event_time"),
        "flow",
    )
    joined = candidates.join(endpoints, [*KEYS, "minute"], "left")
    within = (F.col("event_time") > F.col("prev_time")) & (F.col("event_time") <= F.col("time"))
    padded = F.col("event_time").between(F.col("prev_time") - delta, F.col("time") + delta)
    counts = joined.groupBy(*KEYS, "time").agg(
        F.count_if(within).alias("recorded_trip_events"),
        F.count_if(padded).alias("padded_trip_events"),
        F.sum(F.when(within, F.col("flow")).otherwise(0)).alias("net_recorded_trips"),
    )
    return jumps.join(counts, [*KEYS, "time"]).withColumn(
        "residual", F.col("bike_change") - F.col("net_recorded_trips")
    )


def year_result(spark, year, profiles):
    start, end = f"{year}-01-01", f"{year + 1}-01-01"
    stats = [row for row in profiles if row["source_year"] == year]
    result = {
        "year": year,
        "raw_readings": sum(row["rows"] for row in stats),
        "raw_first_utc": min(row["first_poll"] for row in stats),
        "raw_last_utc": max(row["last_poll"] for row in stats),
        "hourly_rounded_readings": sum(
            row["rows"] for row in stats if row["source"] == "legacy_hourly"
        ),
    }
    if all(row["null_capacity"] == row["rows"] for row in stats):
        return dict(
            result, status="ineligible", reason="No capacity or operating flags; rounded poll times"
        )
    raw = station_snapshots(spark, start, end, year).withColumn("month", local_month())
    # Coordinates/names are needed only in the small lookup, never in the timeline shuffle.
    stations = raw.select(*KEYS, "name_key", "lat", "lon").distinct()
    events = (
        trip_events(
            spark, start, end, tuple(y for y in (year - 1, year, year + 1) if 2015 <= y <= 2026)
        )
        .withColumn("month", local_month())
        .persist(StorageLevel.DISK_ONLY)
    )
    mapping = station_matches(events, stations, ("month",))
    mapped = events.join(F.broadcast(mapping), ["month", "geography", "trip_id"], "left").persist(
        StorageLevel.DISK_ONLY
    )
    coverage = bounded_rows(
        mapped.groupBy("month", "geography")
        .agg(
            F.count("*").alias("endpoints"),
            F.count("station_id").alias("mapped"),
        )
        .orderBy("month", "geography")
    )
    target = WORK / str(year)
    ids = mapped.select(*KEYS).dropna().distinct()
    observation = Observation("interval_exposure")
    snapshots = raw.select(*KEYS, "time", "reported", *COUNTS, "open").join(
        F.broadcast(ids), KEYS, "left_semi"
    )
    station_jumps(snapshots, observation).write.mode("overwrite").parquet(str(target / "jumps"))
    jumps = spark.read.parquet(str(target / "jumps"))
    counted = add_trip_counts(jumps, mapped.dropna(subset=["station_id"])).persist(
        StorageLevel.DISK_ONLY
    )
    evidence = counted.select(
        *KEYS,
        "prev_time",
        "time",
        "seconds",
        "bike_change",
        "dock_change",
        "recorded_trip_events",
        "padded_trip_events",
        "net_recorded_trips",
        "residual",
        F.col("prev_state.bikes").alias("bikes_before"),
        F.col("prev_state.docks").alias("docks_before"),
        F.col("state.bikes").alias("bikes_after"),
        F.col("state.docks").alias("docks_after"),
    )
    strict = evidence.where(
        (F.col("padded_trip_events") == 0) & (F.abs("residual") >= CANDIDATE_THRESHOLD)
    )
    strict.write.mode("overwrite").parquet(str(target / "candidates"))
    counts = []
    for threshold in THRESHOLDS:
        counts.extend(
            bounded_rows(
                evidence.where(F.abs("residual") >= threshold)
                .groupBy(
                    "month",
                    F.when(F.col("residual") > 0, "addition")
                    .otherwise("removal")
                    .alias("direction"),
                )
                .agg(
                    F.count("*").alias("residual_intervals"),
                    F.count_if(F.col("recorded_trip_events") == 0).alias("quiet"),
                    F.count_if(F.col("padded_trip_events") == 0).alias("buffered"),
                    F.count_if(
                        (F.col("padded_trip_events") == 0)
                        & (
                            ((F.col("residual") > 0) & (F.col("bikes_before") == 0))
                            | ((F.col("residual") < 0) & (F.col("docks_before") == 0))
                        )
                    ).alias("from_empty_or_full"),
                )
                .withColumn("threshold", F.lit(threshold))
                .orderBy("month", "direction")
            )
        )
    candidate_total = spark.read.parquet(str(target / "candidates")).count()
    assert candidate_total == sum(
        r["buffered"] for r in counts if r["threshold"] == CANDIDATE_THRESHOLD
    )
    observed = observation.get
    assert observed["intervals"] >= observed["eligible_intervals"] >= candidate_total
    examples = bounded_rows(
        strict.where("residual > 0 AND bikes_before = 0 OR residual < 0 AND docks_before = 0")
        .orderBy("time", "station_id")
        .limit(6)
    )
    for frame in (counted, mapped, events):
        frame.unpersist()
    return dict(
        result,
        status="scanned",
        exposure=observed,
        coverage=coverage,
        counts=counts,
        candidate_total=candidate_total,
        examples=examples,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", nargs="+", type=int, default=list(range(2016, 2027)))
    parser.add_argument("--threads", type=int, default=16)
    parser.add_argument("--memory", default="26g")
    parser.add_argument(
        "--recompute", action="store_true", help="Rebuild selected annual checkpoints"
    )
    args = parser.parse_args()
    profiles = json.loads((ROOT / "reports/spark_eda/station_raw_profiles.json").read_text())
    spark = session(args.threads, args.memory)
    try:
        for year in args.years:
            marker = WORK / f"{year}.json"
            if args.recompute or not marker.exists():
                marker.unlink(missing_ok=True)
                print(f"{year}: starting", flush=True)
                save_json(marker, year_result(spark, year, profiles))
            print(f"{year}: complete", flush=True)
        if all((WORK / f"{year}.json").exists() for year in range(2016, 2027)):
            save_json(
                REPORT, [json.loads((WORK / f"{y}.json").read_text()) for y in range(2016, 2027)]
            )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
