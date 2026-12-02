"""Screen inventory changes for potential rebalancing using observed trip flow."""

import argparse
from pathlib import Path

from pyspark import StorageLevel
from pyspark.sql import Window
from pyspark.sql import functions as F

from .runtime import OUTPUT, ROOT, bounded_rows, save_json, session

START = "2025-07-14"
END = "2025-07-21"
NY = "America/New_York"
MAX_GAP = 180
MAX_REPORT_AGE = 180
MATCH_RADIUS_M = 50
THRESHOLDS = (3, 5, 10)
CANDIDATE_THRESHOLD = 5
BOUNDARY_SECONDS = 60
REPORT = ROOT / "reports/spark_eda/rebalancing.json"
CANDIDATES = OUTPUT / "rebalancing_20250714_candidates"

COUNTS = ["bikes", "docks", "disabled_bikes", "disabled_docks", "capacity"]


def name_key(column):
    return F.trim(F.regexp_replace(F.lower(F.trim(column)), r"\s+", " "))


def trip_events(spark, start=START, end=END, years=(2025,)):
    """Include both archives so cross-border ride endpoints can be counted."""
    paths = [
        str(path)
        for city in ("NYC", "JC")
        for year in years
        for path in sorted((OUTPUT / "trips" / city / str(year)).glob("normalized_*"))
    ]
    if not all(any(Path(p).parents[1].name == city for p in paths) for city in ("NYC", "JC")):
        raise ValueError("Run the Spark trip profiles for both NYC and JC first")
    trips = spark.read.parquet(*paths)
    local_bounds = [F.lit(d).cast("timestamp_ntz") for d in (start, end)]
    sides = []
    for side, clock, flow in [("start", "started_local", -1), ("end", "ended_local", 1)]:
        time = F.col(clock)
        sides.append(
            trips.where((time >= local_bounds[0]) & (time < local_bounds[1])).select(
                "geography",
                F.col(f"{side}_station_id").alias("trip_id"),
                name_key(F.col(f"{side}_station_name")).alias("name_key"),
                F.col(f"{side}_lat").alias("lat"),
                F.col(f"{side}_lon").alias("lon"),
                F.to_utc_timestamp(time.cast("timestamp"), NY).alias("time"),
                F.lit(flow).alias("flow"),
            )
        )
    return sides[0].unionByName(sides[1])


def station_snapshots(spark, start=START, end=END, year=2025):
    """Keep both polling and reporting times to screen out stale observations."""
    start, end = [F.to_utc_timestamp(F.lit(d).cast("timestamp"), NY) for d in (start, end)]
    return (
        spark.read.parquet(str(ROOT / f"data/raw/station_status/citi_bike_stations_{year}.parquet"))
        .where((F.col("fetched_at") >= start) & (F.col("fetched_at") < end))
        .where(F.col("station_id").isNotNull())
        .select(
            "station_id",
            name_key(F.col("station_name")).alias("name_key"),
            "lat",
            "lon",
            F.col("fetched_at").alias("time"),
            F.col("station_status_last_reported").alias("reported"),
            F.col("num_bikes_available").alias("bikes"),
            F.col("num_docks_available").alias("docks"),
            F.col("num_bikes_disabled").alias("disabled_bikes"),
            F.col("num_docks_disabled").alias("disabled_docks"),
            "capacity",
            (F.col("is_installed") & F.col("is_renting") & F.col("is_returning")).alias("open"),
        )
    )


def station_matches(events, status, periods=()):
    """A week-specific mapping requires a unique name and nearby coordinates."""
    trip_keys = [*periods, "geography", "trip_id", "name_key"]
    locations = (
        events.dropna(subset=[*trip_keys, "lat", "lon"])
        .groupBy(*trip_keys)
        .agg(
            F.expr("percentile_approx(lat, 0.5)").alias("lat"),
            F.expr("percentile_approx(lon, 0.5)").alias("lon"),
        )
    )
    station_locations = (
        status.dropna(subset=["name_key", "lat", "lon"])
        .select(*periods, "station_id", "name_key", "lat", "lon")
        .distinct()
    )
    pairs = locations.alias("t").join(station_locations.alias("s"), [*periods, "name_key"])
    # Local planar approximation near NYC. Only used for the 50 m screening rule.
    distance = F.sqrt(
        ((F.col("t.lat") - F.col("s.lat")) * 111_200) ** 2
        + ((F.col("t.lon") - F.col("s.lon")) * 84_400) ** 2
    )
    possible = pairs.where(distance <= MATCH_RADIUS_M).select(*trip_keys, "station_id").distinct()
    return (
        possible.groupBy(*periods, "geography", "trip_id")
        .agg(
            F.countDistinct("station_id").alias("matches"),
            F.first("station_id").alias("station_id"),
        )
        .where(F.col("matches") == 1)
        .drop("matches")
    )


def inventory_intervals(snapshots, events):
    """Use cumulative counts for each (previous poll, current poll] interval."""
    state_fields = [*COUNTS, "reported", "open"]
    state = F.struct(*state_fields)
    # Identical states collapse. Conflicting states are flagged and remain a barrier.
    polls = snapshots.groupBy("station_id", "time").agg(
        F.first(state).alias("state"), (F.min(state) == F.max(state)).alias("unique_state")
    )
    flow = events.groupBy("station_id", "time").agg(
        F.count("*").alias("trip_events"), F.sum("flow").alias("net_trips")
    )
    ordered = Window.partitionBy("station_id").orderBy("time")
    running = ordered.rowsBetween(Window.unboundedPreceding, Window.currentRow)
    timeline = polls.join(flow, ["station_id", "time"], "full")
    boundary = (
        Window.partitionBy("station_id")
        .orderBy(F.unix_micros("time"))
        .rangeBetween(-BOUNDARY_SECONDS * 1_000_000, BOUNDARY_SECONDS * 1_000_000)
    )
    timeline = timeline.withColumn(
        "nearby_trip_events", F.sum(F.coalesce("trip_events", F.lit(0))).over(boundary)
    )
    for col in ["trip_events", "net_trips"]:
        timeline = timeline.withColumn(col, F.sum(F.coalesce(col, F.lit(0))).over(running))
    poll_counts = timeline.where(F.col("state").isNotNull())
    for col in ["time", "state", "unique_state", "trip_events", "net_trips", "nearby_trip_events"]:
        poll_counts = poll_counts.withColumn(f"prev_{col}", F.lag(col).over(ordered))
    intervals = poll_counts.where(F.col("prev_time").isNotNull()).select(
        "station_id",
        "time",
        "prev_time",
        "state",
        "prev_state",
        "unique_state",
        "prev_unique_state",
        (F.col("time").cast("double") - F.col("prev_time").cast("double")).alias("seconds"),
        (F.col("trip_events") - F.col("prev_trip_events")).alias("recorded_trip_events"),
        (F.col("net_trips") - F.col("prev_net_trips")).alias("net_recorded_trips"),
        ((F.col("nearby_trip_events") == 0) & (F.col("prev_nearby_trip_events") == 0)).alias(
            "quiet_boundaries"
        ),
    )
    bike_change = F.col("state.bikes") - F.col("prev_state.bikes")
    dock_change = F.col("state.docks") - F.col("prev_state.docks")
    result = intervals.withColumn("bike_change", bike_change).withColumn("dock_change", dock_change)
    result = result.withColumn("residual", bike_change - F.col("net_recorded_trips"))
    return screen_intervals(result)


def screen_intervals(result):
    """Apply the same state and timing checks in both analyses."""
    clean = (
        F.col("unique_state")
        & F.col("prev_unique_state")
        & F.col("state.open")
        & F.col("prev_state.open")
        & F.col("seconds").between(1, MAX_GAP)
        & (F.col("state.reported") > F.col("prev_state.reported"))
    )
    for prefix, clock in [("state", "time"), ("prev_state", "prev_time")]:
        age = F.col(clock).cast("double") - F.col(f"{prefix}.reported").cast("double")
        clean = clean & age.between(0, MAX_REPORT_AGE)
        for field in COUNTS:
            clean = clean & (F.col(f"{prefix}.{field}") >= 0)
    for field in ["capacity", "disabled_bikes", "disabled_docks"]:
        clean = clean & (F.col(f"state.{field}") == F.col(f"prev_state.{field}"))
    return result.withColumn(
        "eligible",
        F.coalesce(clean & (F.col("bike_change") == -F.col("dock_change")), F.lit(False)),
    )


def analyze(spark):
    status = station_snapshots(spark).persist(StorageLevel.DISK_ONLY)
    events = trip_events(spark).persist(StorageLevel.DISK_ONLY)
    mapping = station_matches(events, status)
    mapped = events.join(F.broadcast(mapping), ["geography", "trip_id"], "left").persist(
        StorageLevel.DISK_ONLY
    )
    coverage = bounded_rows(
        mapped.groupBy("geography")
        .agg(F.count("*").alias("endpoints"), F.count("station_id").alias("mapped"))
        .orderBy("geography")
    )
    station_ids = mapped.select("station_id").dropna().distinct()
    intervals = inventory_intervals(
        status.join(F.broadcast(station_ids), "station_id", "left_semi"),
        mapped.where(F.col("station_id").isNotNull()),
    ).persist(StorageLevel.DISK_ONLY)
    totals = bounded_rows(
        intervals.agg(
            F.count("*").alias("intervals"),
            F.countDistinct("station_id").alias("matched_stations"),
            F.count_if("eligible").alias("eligible_intervals"),
            F.count_if(F.col("eligible") & (F.col("residual") == 0)).alias("fully_explained"),
            F.count_if(F.col("eligible") & (F.col("residual") != 0)).alias("nonzero_residual"),
        )
    )[0]
    clean = intervals.where("eligible")
    counts = []
    for threshold in THRESHOLDS:
        counts.extend(
            bounded_rows(
                clean.where(F.abs("residual") >= threshold)
                .groupBy(
                    F.when(F.col("residual") > 0, "addition")
                    .otherwise("removal")
                    .alias("direction")
                )
                .agg(
                    F.count("*").alias("intervals"),
                    F.count_if(F.col("recorded_trip_events") == 0).alias("no_logged_trips"),
                    F.count_if(
                        (F.col("recorded_trip_events") == 0) & F.col("quiet_boundaries")
                    ).alias("no_logged_trips_with_buffer"),
                )
                .withColumn("threshold", F.lit(threshold))
                .orderBy("direction")
            )
        )
    strong = clean.where(
        (F.abs("residual") >= CANDIDATE_THRESHOLD)
        & (F.col("recorded_trip_events") == 0)
        & F.col("quiet_boundaries")
    )
    hour = F.hour(F.from_utc_timestamp("time", NY)).alias("local_end_hour")
    hourly = bounded_rows(
        strong.groupBy(hour)
        .agg(
            F.count_if(F.col("residual") > 0).alias("addition"),
            F.count_if(F.col("residual") < 0).alias("removal"),
            F.count_if((F.col("residual") > 0) & (F.col("prev_state.bikes") == 0)).alias(
                "from_empty"
            ),
            F.count_if((F.col("residual") < 0) & (F.col("prev_state.docks") == 0)).alias(
                "from_full"
            ),
        )
        .orderBy("local_end_hour")
    )
    names = status.groupBy("station_id").agg(F.min("name_key").alias("station_name_key"))
    examples = strong.select(
        "station_id",
        "prev_time",
        "time",
        "seconds",
        "recorded_trip_events",
        "residual",
        F.col("prev_state.bikes").alias("bikes_before"),
        F.col("state.bikes").alias("bikes_after"),
        F.col("prev_state.docks").alias("docks_before"),
        F.col("state.docks").alias("docks_after"),
        F.col("prev_state.reported").alias("report_before"),
        F.col("state.reported").alias("report_after"),
        F.when(F.col("residual") > 0, "addition").otherwise("removal").alias("direction"),
    ).join(F.broadcast(names), "station_id", "left")
    examples.write.mode("overwrite").parquet(str(CANDIDATES))
    sample = []
    for direction, before in [
        ("addition", "bikes_before"),
        ("removal", "docks_before"),
    ]:
        sample.extend(
            bounded_rows(
                examples.where(F.col("direction") == direction)
                .orderBy(
                    (F.col(before) == 0).desc(), F.abs("residual").desc(), "time", "station_id"
                )
                .limit(8)
            )
        )
    return {
        "window_local": [START, END],
        "max_gap_seconds": MAX_GAP,
        "max_report_age_seconds": MAX_REPORT_AGE,
        "match_radius_m": MATCH_RADIUS_M,
        "candidate_threshold": CANDIDATE_THRESHOLD,
        "boundary_seconds": BOUNDARY_SECONDS,
        "spark": spark.version,
        "coverage": coverage,
        "totals": totals,
        "sensitivity": counts,
        "hourly": hourly,
        "examples": sample,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", type=int, default=12)
    parser.add_argument("--memory", default="16g")
    args = parser.parse_args()
    spark = session(args.threads, args.memory)
    try:
        results = analyze(spark)
        save_json(REPORT, results)
        print(results["totals"], flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
