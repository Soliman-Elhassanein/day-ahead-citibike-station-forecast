"""Full-data Spark station profiling; no training or cleaning thresholds."""

import hashlib
import json
from pathlib import Path

from pyspark.sql import functions as F

from .runtime import OUTPUT, ROOT, bounded_rows, save_json

NY = "America/New_York"


def station_flags(raw):
    """Keep measurement failures, missing flags and outcomes distinct."""
    bikes = F.col("num_bikes_available")
    docks = F.col("num_docks_available")
    flags = {
        "bike_missing": bikes.isNull(),
        "dock_missing": docks.isNull(),
        "negative": (bikes < 0) | (docks < 0),
        "both_zero": (bikes == 0) & (docks == 0),
        "capacity_missing": F.col("capacity").isNull(),
        "capacity_nonpositive": F.col("capacity") <= 0,
        "over_capacity": (
            bikes
            + docks
            + F.coalesce("num_bikes_disabled", F.lit(0))
            + F.coalesce("num_docks_disabled", F.lit(0))
        )
        > F.col("capacity"),
        "not_operating": (~F.col("is_installed"))
        | (~F.col("is_renting"))
        | (~F.col("is_returning")),
        "unknown_operability": F.col("is_installed").isNull()
        | F.col("is_renting").isNull()
        | F.col("is_returning").isNull(),
        "stale_over_hour": (
            F.col("fetched_at").cast("double")
            - F.col("station_status_last_reported").cast("double")
        )
        > 3600,
        "future_report": F.col("station_status_last_reported") > F.col("fetched_at"),
        "future_information": F.col("station_information_fetched_at") > F.col("fetched_at"),
        "temporary_id": F.col("station_id").startswith("motivate_"),
    }
    result = raw
    for name, condition in flags.items():
        result = result.withColumn(name, condition)
    return result


def station_hour(raw):
    """UTC key preserves repeated DST hours; unavailable targets remain null."""
    frame = station_flags(raw).withColumn("hour_utc", F.date_trunc("hour", "fetched_at"))
    operating = F.col("is_installed") & F.col("is_renting") & F.col("is_returning")
    bike_valid = F.col("num_bikes_available") >= 0
    dock_valid = F.col("num_docks_available") >= 0
    metrics = [
        F.count("*").alias("readings"),
        F.sum(F.when(F.col("source") != "legacy_hourly", 1).otherwise(0)).alias("precise_readings"),
        F.sum(bike_valid.cast("long")).alias("valid_bike_readings"),
        F.sum(dock_valid.cast("long")).alias("valid_dock_readings"),
        F.max(F.when(bike_valid, (F.col("num_bikes_available") == 0).cast("int"))).alias(
            "shortage"
        ),
        F.max(F.when(dock_valid, (F.col("num_docks_available") == 0).cast("int"))).alias(
            "overflow"
        ),
        F.max(
            F.when(operating & bike_valid, (F.col("num_bikes_available") == 0).cast("int"))
        ).alias("operating_shortage"),
        F.max(
            F.when(operating & dock_valid, (F.col("num_docks_available") == 0).cast("int"))
        ).alias("operating_overflow"),
        F.avg("num_bikes_available").alias("avg_bikes"),
        F.avg("num_docks_available").alias("avg_docks"),
        F.min("capacity").alias("capacity_min"),
        F.max("capacity").alias("capacity_max"),
    ]
    for name in [
        "negative",
        "both_zero",
        "not_operating",
        "unknown_operability",
        "stale_over_hour",
        "future_information",
        "temporary_id",
    ]:
        metrics.append(F.max(F.col(name).cast("int")).alias(name))
    values = frame.groupBy("station_id", "hour_utc").agg(*metrics)
    # Keep distinct-poll keys narrow instead of duplicating the wide quality
    # payload in Spark's Expand plan for multiple COUNT DISTINCT expressions.
    polls = (
        raw.groupBy("station_id", "fetched_at")
        .agg(
            F.max(F.when(F.col("source") != "legacy_hourly", 1).otherwise(0)).alias("precise_poll")
        )
        .withColumn("hour_utc", F.date_trunc("hour", "fetched_at"))
    )
    polls = polls.groupBy("station_id", "hour_utc").agg(
        F.count("*").alias("distinct_poll_times"),
        F.sum("precise_poll").alias("distinct_precise_poll_times"),
    )
    a, b = values.alias("a"), polls.alias("b")
    return a.join(
        b, a.station_id.eqNullSafe(b.station_id) & a.hour_utc.eqNullSafe(b.hour_utc), "left"
    ).select("a.*", "b.distinct_poll_times", "b.distinct_precise_poll_times")


def profile_stations(spark, years=None):
    """Scan every selected annual Parquet; reuse only matching successful caches."""
    files = sorted((ROOT / "data/raw/station_status").glob("citi_bike_stations_*.parquet"))
    code = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for path in files:
        year = int(path.stem[-4:])
        if years and year not in years:
            continue
        target = OUTPUT / "stations" / str(year)
        marker = target / "complete.json"
        identity = {
            "bytes": path.stat().st_size,
            "mtime_ns": path.stat().st_mtime_ns,
            "code_sha256": code,
        }
        if marker.exists() and json.loads(marker.read_text())["identity"] == identity:
            print(f"station {year}: reuse complete profile", flush=True)
            continue
        print(f"station {year}: scan raw readings", flush=True)
        raw = spark.read.parquet(str(path))
        flagged = station_flags(raw)
        raw_metrics = [
            F.count("*").alias("rows"),
            F.min("fetched_at").alias("first_poll"),
            F.max("fetched_at").alias("last_poll"),
        ]
        raw_metrics += [
            F.sum(F.col(c).isNull().cast("long")).alias("null_" + c) for c in raw.columns
        ]
        raw_metrics += [
            F.sum(F.col(c).cast("long")).alias(c + "_rows")
            for c in flagged.columns
            if c not in raw.columns
        ]
        profile = bounded_rows(flagged.groupBy("source", "region_id").agg(*raw_metrics))
        save_json(target / "raw_profile.json", profile)
        raw.groupBy("station_id", "legacy_id", "station_name", "region_id").agg(
            F.count("*").alias("readings"),
            F.min("fetched_at").alias("first_poll"),
            F.max("fetched_at").alias("last_poll"),
        ).write.mode("overwrite").parquet(str(target / "identity"))
        print(f"station {year}: build observed station-hours", flush=True)
        station_hour(raw).write.mode("overwrite").option("compression", "zstd").parquet(
            str(target / "hourly")
        )
        save_json(
            marker,
            {
                "identity": identity,
                "input": str(path),
                "schema": raw.schema.jsonValue(),
                "year": year,
            },
        )
        print(f"station {year}: complete", flush=True)
