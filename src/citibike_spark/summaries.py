"""Spark summaries with explicit handling of annual-file boundary overlaps."""

import hashlib
import json

from pyspark.sql import Window
from pyspark.sql import functions as F

from .runtime import OUTPUT, bounded_rows, save_json

NY = "America/New_York"


def merge_source_hours(union):
    """One observed hour per raw station ID, preserving overlap evidence."""
    sums = [
        "readings",
        "precise_readings",
        "distinct_precise_poll_times",
        "valid_bike_readings",
        "valid_dock_readings",
    ]
    maxima = [
        "shortage",
        "overflow",
        "operating_shortage",
        "operating_overflow",
        "negative",
        "both_zero",
        "not_operating",
        "unknown_operability",
        "stale_over_hour",
        "future_information",
        "temporary_id",
    ]
    return union.groupBy("station_id", "hour_utc").agg(
        *[F.sum(c).alias(c) for c in sums],
        *[F.max(c).alias(c) for c in maxima],
        F.count("*").alias("source_file_hour_groups"),
    )


def expected_prior_hours(day, days=14):
    """Actual UTC duration of prior New York calendar days, including DST."""
    end = F.to_utc_timestamp(day.cast("timestamp"), NY)
    start = F.to_utc_timestamp(F.date_sub(day, days).cast("timestamp"), NY)
    return (end.cast("long") - start.cast("long")) / 3600


def summarize_stations(spark):
    """Aggregate observed hours; keep missing observations out of denominators."""
    paths = sorted(
        p for p in (OUTPUT / "stations").glob("*/hourly") if (p.parent / "complete.json").exists()
    )
    if len(paths) != 11:
        raise ValueError("Full station summaries require all eleven completed annual profiles")
    frames = [
        spark.read.parquet(str(p)).withColumn("year", F.lit(int(p.parent.name)))
        for p in paths
        if (p.parent / "complete.json").exists()
    ]
    if not frames:
        raise ValueError("No completed station profiles")
    union = frames[0]
    for frame in frames[1:]:
        union = union.unionByName(frame)
    # Some annual files extend into the next UTC year. Unioning their hourly
    # tables would duplicate station-hours and inflate coverage windows. Merge
    # the hour keys explicitly, retain source-row counts, and flag overlaps.
    canonical = OUTPUT / "canonical_station_hourly"
    fingerprints = [json.loads((p.parent / "complete.json").read_text()) for p in paths]
    fingerprint = hashlib.sha256(
        (json.dumps(fingerprints, sort_keys=True) + "canonical-hour-v1").encode()
    ).hexdigest()
    marker = OUTPUT / "canonical_station_hourly_complete.json"
    if not marker.exists() or json.loads(marker.read_text())["fingerprint"] != fingerprint:
        merged = merge_source_hours(union)
        merged.write.mode("overwrite").option("compression", "zstd").parquet(str(canonical))
        save_json(
            marker,
            {
                "fingerprint": fingerprint,
                "note": "Hour outcomes merged; source rows not deduplicated across files.",
            },
        )
    hourly = spark.read.parquet(str(canonical)).withColumn("year", F.year("hour_utc"))
    hourly = hourly.withColumn("month", F.date_format("hour_utc", "yyyy-MM"))
    local = F.from_utc_timestamp("hour_utc", NY)
    hourly = hourly.withColumn("local_hour", F.hour(local)).withColumn(
        "local_weekday", F.dayofweek(local)
    )
    aggregates = [
        F.count("*").alias("station_hours"),
        F.sum("readings").alias("readings"),
        F.sum((F.col("source_file_hour_groups") > 1).cast("long")).alias(
            "hours_with_multiple_source_files"
        ),
        F.sum(F.col("precise_readings") - F.col("distinct_precise_poll_times")).alias(
            "repeated_precise_station_poll_keys"
        ),
        F.avg("shortage").alias("shortage_rate"),
        F.count("shortage").alias("shortage_observed_hours"),
        F.avg("overflow").alias("overflow_rate"),
        F.count("overflow").alias("overflow_observed_hours"),
        F.avg("operating_shortage").alias("operating_shortage_rate"),
        F.count("operating_shortage").alias("operating_observed_hours"),
        F.avg("operating_overflow").alias("operating_overflow_rate"),
        F.avg("both_zero").alias("both_zero_hour_share"),
        F.avg("unknown_operability").alias("unknown_operability_hour_share"),
        F.avg("not_operating").alias("not_operating_hour_share"),
        F.avg("stale_over_hour").alias("stale_hour_share"),
        F.expr("percentile_approx(readings, array(0.1,0.5,0.9),10000)").alias("reading_quantiles"),
    ]
    for name, keys in [
        ("yearly", ["year"]),
        ("monthly", ["month"]),
        ("local_patterns", ["year", "local_weekday", "local_hour"]),
    ]:
        counts = hourly.groupBy(*keys).agg(*aggregates)
        for column, label in [("station_id", "stations"), ("hour_utc", "system_hours")]:
            narrow = (
                hourly.select(*keys, column)
                .filter(F.col(column).isNotNull())
                .distinct()
                .groupBy(*keys)
                .count()
                .withColumnRenamed("count", label)
            )
            counts = counts.join(narrow, keys, "left")
        save_json(OUTPUT / "summary" / f"station_{name}.json", bounded_rows(counts.orderBy(*keys)))
    observed = hourly.select("year", "hour_utc").distinct()
    expected = (
        observed.groupBy("year")
        .agg(F.min("hour_utc").alias("first"), F.max("hour_utc").alias("last"))
        .select(
            "year",
            F.explode(F.sequence("first", "last", F.expr("INTERVAL 1 HOUR"))).alias("hour_utc"),
        )
    )
    missing = expected.join(observed, ["year", "hour_utc"], "left_anti")
    save_json(
        OUTPUT / "summary/station_missing_system_hours.json",
        bounded_rows(missing.orderBy("hour_utc"), limit=20000),
    )
    coverage = (
        hourly.groupBy("year", "station_id")
        .agg(
            F.count("*").alias("observed_hours"),
            F.min("hour_utc").alias("first_hour"),
            F.max("hour_utc").alias("last_hour"),
            F.avg("shortage").alias("shortage_rate"),
            F.avg("overflow").alias("overflow_rate"),
        )
        .withColumn(
            "hours_between_endpoints",
            (F.col("last_hour").cast("long") - F.col("first_hour").cast("long")) / 3600 + 1,
        )
        .withColumn("coverage", F.col("observed_hours") / F.col("hours_between_endpoints"))
    )
    coverage.write.mode("overwrite").parquet(str(OUTPUT / "station_coverage"))
    save_json(
        OUTPUT / "summary/station_coverage.json",
        bounded_rows(
            coverage.groupBy("year")
            .agg(
                F.count("*").alias("stations"),
                F.expr("percentile_approx(coverage,array(0.1,0.5,0.9))").alias(
                    "coverage_quantiles"
                ),
                F.expr("percentile_approx(shortage_rate,array(0.1,0.5,0.9))").alias(
                    "shortage_rate_quantiles"
                ),
            )
            .orderBy("year")
        ),
    )
    # Generate all local calendar days between first/last observations, including
    # days with zero readings. Range windows use calendar-day indices, not rows.
    daily = (
        hourly.withColumn("day", F.to_date(local))
        .groupBy("station_id", "day")
        .agg(F.count("*").alias("observed_hours"))
    )
    bounds = daily.groupBy("station_id").agg(
        F.min("day").alias("first"), F.max("day").alias("last")
    )
    calendar = bounds.select(
        "station_id", F.explode(F.sequence("first", "last")).alias("day")
    ).join(daily, ["station_id", "day"], "left")
    calendar = calendar.fillna({"observed_hours": 0}).withColumn(
        "day_index", F.datediff("day", F.lit("1970-01-01"))
    )
    window = Window.partitionBy("station_id").orderBy("day_index").rangeBetween(-14, -1)
    windows = calendar.withColumn("previous_hours", F.sum("observed_hours").over(window))
    windows = (
        windows.withColumn("previous_days", F.count("*").over(window))
        .filter(F.col("previous_days") == 14)
        .withColumn("expected_hours", expected_prior_hours(F.col("day")))
    )
    save_json(
        OUTPUT / "summary/station_14day.json",
        bounded_rows(
            windows.groupBy(F.year("day").alias("year"))
            .agg(
                F.count("*").alias("eligible_calendar_station_days"),
                F.avg(
                    (F.col("previous_hours") / F.col("expected_hours") >= 0.9).cast("double")
                ).alias("share_at_least_90pct"),
                F.avg((F.col("previous_hours") == F.col("expected_hours")).cast("double")).alias(
                    "share_all_hours"
                ),
            )
            .orderBy("year")
        ),
    )
    print("station summary complete", flush=True)
