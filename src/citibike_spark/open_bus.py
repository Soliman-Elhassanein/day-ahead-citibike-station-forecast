"""Build observed station-hour rows from The Open Bus snapshot archive."""

import argparse
import hashlib
import json
from collections import defaultdict
from functools import reduce
from pathlib import Path
from tempfile import TemporaryDirectory

from pyspark.sql import functions as F

from .runtime import OUTPUT, ROOT, bounded_rows, save_json, session
from .stations import NY

MANIFEST = ROOT / "reports/open_bus_station_archive.json"
DESTINATION = ROOT / "data/processed/open_bus_station_hourly"
KEYS = ["station_id", "hour_local"]


def read_source(spark):
    packs = defaultdict(list)
    inventory = json.loads(MANIFEST.read_text())["files"]
    for entry in inventory:
        path = ROOT / entry["path"]
        if path.stat().st_size != entry["bytes"]:
            raise ValueError(f"Archive size changed: {path}")
        with path.open() as stream:
            columns = tuple(stream.readline().rstrip("\r\n").split("\t"))
        packs[columns].append(str(path))
    fields = [
        "dock_id",
        "dock_name",
        "date",
        "hour",
        "minute",
        "pm",
        "avail_bikes",
        "avail_docks",
        "tot_docks",
        "_lat",
        "_long",
        "in_service",
    ]
    batches = []
    for columns, paths in packs.items():
        frame = (
            spark.read.schema(", ".join(f"`{col}` string" for col in columns))
            .option("header", True)
            .option("sep", "\t")
            .option("mode", "FAILFAST")
            .csv(paths)
            .select(
                *fields,
                F.regexp_extract(F.input_file_name(), r"(\d{4}-\d{2})\.csv$", 1).alias(
                    "source_month"
                ),
            )
        )
        batches.append(frame)
    return reduce(lambda left, right: left.unionByName(right), batches)


def normalize(raw):
    hour = F.col("hour").try_cast("int")
    minute = F.col("minute").try_cast("int")
    pm = F.col("pm").try_cast("int")
    clock_ok = hour.between(1, 12) & minute.between(0, 59) & pm.isin(0, 1)
    day = F.when(F.col("date").rlike(r"^\d{2}-\d{2}-\d{2}$"), F.concat(F.lit("20"), "date"))
    wall = F.concat_ws(
        " ", day, F.format_string("%02d:%02d:00", F.pmod(hour, F.lit(12)) + 12 * pm, minute)
    )
    parsed = F.when(
        clock_ok & day.isNotNull() & (F.substring(day, 1, 7) == F.col("source_month")),
        wall.try_cast("timestamp_ntz"),
    )
    return raw.select(
        F.when(F.length(F.trim("dock_id")) > 0, F.trim("dock_id")).alias("station_id"),
        F.col("dock_name").alias("station_name"),
        F.col("_lat").try_cast("double").alias("latitude"),
        F.col("_long").try_cast("double").alias("longitude"),
        parsed.alias("poll_local"),
        F.col("avail_bikes").try_cast("int").alias("available_bikes"),
        F.col("avail_docks").try_cast("int").alias("free_docks"),
        F.col("tot_docks").try_cast("int").alias("reported_total_docks"),
        F.col("in_service").try_cast("int").alias("in_service"),
        "source_month",
    )


def hourly(readings):
    valid = readings.where("station_id IS NOT NULL AND poll_local IS NOT NULL")
    local = F.date_trunc("hour", "poll_local").cast("timestamp_ntz")
    stats = (
        valid.withColumn("hour_local", local)
        .groupBy(*KEYS, "source_month")
        .agg(
            F.count("*").alias("status_readings"),
            F.countDistinct("poll_local").alias("distinct_poll_minutes"),
            F.count_if(F.col("in_service") == 1).alias("in_service_readings"),
            F.count_if(F.col("available_bikes") >= 0).alias("valid_bike_readings"),
            F.count_if(F.col("free_docks") >= 0).alias("valid_dock_readings"),
            F.max(F.when(F.col("available_bikes") >= 0, F.col("available_bikes") == 0)).alias(
                "was_empty"
            ),
            F.max(F.when(F.col("free_docks") >= 0, F.col("free_docks") == 0)).alias("was_full"),
            F.avg(F.when(F.col("available_bikes") >= 0, F.col("available_bikes"))).alias(
                "avg_available_bikes"
            ),
            F.avg(F.when(F.col("free_docks") >= 0, F.col("free_docks"))).alias("avg_free_docks"),
            F.min(F.when(F.col("reported_total_docks") > 0, F.col("reported_total_docks"))).alias(
                "reported_docks_min"
            ),
            F.max(F.when(F.col("reported_total_docks") > 0, F.col("reported_total_docks"))).alias(
                "reported_docks_max"
            ),
            F.min(F.struct("station_name", "latitude", "longitude")).alias("station"),
            F.countDistinct(F.struct("station_name", "latitude", "longitude")).alias(
                "station_metadata_variants"
            ),
        )
    )
    wall = F.col("hour_local").cast("timestamp")
    utc = F.to_utc_timestamp(wall, NY)
    one_hour = F.expr("INTERVAL 1 HOUR")
    unique_clock = (
        (F.from_utc_timestamp(utc, NY) == wall)
        & (F.from_utc_timestamp(utc + one_hour, NY) != wall)
        & (F.from_utc_timestamp(utc - one_hour, NY) != wall)
    )
    return stats.select(
        *KEYS,
        F.when(unique_clock, utc).alias("hour_utc"),
        "station.*",
        *(name for name in stats.columns if name not in {*KEYS, "station"}),
    )


def overlap(spark, rows):
    october = rows.where("source_month = '2016-10'").alias("o")
    annual = (
        spark.read.parquet(str(OUTPUT / "stations/2016/hourly"))
        .where("hour_utc >= '2016-09-30' AND hour_utc < '2016-11-03'")
        .alias("a")
    )
    offsets = spark.createDataFrame([(hour,) for hour in range(3, 7)], "offset_hours int")
    aligned = october.crossJoin(F.broadcast(offsets)).join(
        annual,
        (F.col("o.station_id") == F.col("a.station_id"))
        & (
            F.col("o.hour_local").cast("timestamp") + F.expr("offset_hours * INTERVAL 1 HOUR")
            == F.col("a.hour_utc")
        ),
    )
    return bounded_rows(
        aligned.groupBy("offset_hours")
        .agg(
            F.count("*").alias("matched_hours"),
            F.countDistinct("o.station_id").alias("matched_station_ids"),
            F.avg(F.abs(F.col("o.avg_available_bikes") - F.col("a.avg_bikes"))).alias(
                "mean_abs_bike_difference"
            ),
            F.avg(F.abs(F.col("o.avg_free_docks") - F.col("a.avg_docks"))).alias(
                "mean_abs_dock_difference"
            ),
            F.count_if(F.col("o.was_empty") != F.col("a.shortage").cast("boolean")).alias(
                "empty_disagreements"
            ),
            F.count_if(F.col("o.was_full") != F.col("a.overflow").cast("boolean")).alias(
                "full_disagreements"
            ),
            F.count_if(F.col("o.was_empty").isNotNull() & F.col("a.shortage").isNotNull()).alias(
                "empty_compared"
            ),
            F.count_if(F.col("o.was_full").isNotNull() & F.col("a.overflow").isNotNull()).alias(
                "full_compared"
            ),
        )
        .orderBy("offset_hours")
    )


def build(spark, output):
    if output.exists():
        raise FileExistsError(output)
    readings = normalize(read_source(spark)).persist()
    try:
        source = bounded_rows(
            readings.groupBy("source_month")
            .agg(
                F.count("*").alias("raw_rows"),
                F.count_if(F.col("station_id").isNull() | F.col("poll_local").isNull()).alias(
                    "unkeyed_rows"
                ),
                F.count_if(F.col("available_bikes") < 0).alias("negative_bike_counts"),
                F.count_if(F.col("free_docks") < 0).alias("negative_dock_counts"),
            )
            .orderBy("source_month")
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".open-bus-", dir=output.parent) as folder:
            published = Path(folder) / "dataset"
            hourly(readings).repartition("source_month").sortWithinPartitions(
                *KEYS
            ).write.partitionBy("source_month").option("compression", "snappy").parquet(
                str(published)
            )
            rows = spark.read.parquet(str(published))
            months = bounded_rows(
                rows.groupBy("source_month")
                .agg(
                    F.count("*").alias("station_hours"),
                    F.countDistinct(F.struct(*KEYS)).alias("unique_keys"),
                    F.countDistinct("station_id").alias("stations"),
                    F.countDistinct(F.to_date("hour_local")).alias("observed_dates"),
                    F.sum("status_readings").alias("readings"),
                    F.count_if("was_empty").alias("empty_hours"),
                    F.count_if("was_full").alias("full_hours"),
                    F.count_if(F.col("hour_utc").isNull()).alias("ambiguous_or_invalid_utc_hours"),
                    F.count_if(F.col("station_metadata_variants") > 1).alias(
                        "mixed_metadata_hours"
                    ),
                )
                .orderBy("source_month")
            )
            for raw, result in zip(source, months, strict=True):
                if (
                    raw["source_month"] != result["source_month"]
                    or raw["raw_rows"] - raw["unkeyed_rows"] != result["readings"]
                    or result["station_hours"] != result["unique_keys"]
                ):
                    raise ValueError(f"Source and station-hour counts differ: {raw}, {result}")
            checks = overlap(spark, rows)
            if min(checks, key=lambda row: row["mean_abs_bike_difference"])["offset_hours"] != 4:
                raise ValueError(f"October overlap does not support New York local time: {checks}")
            manifest = {
                "input_manifest_sha256": hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
                "output": str(output.relative_to(ROOT) if output.is_relative_to(ROOT) else output),
                "spark_version": spark.version,
                "schema": rows.schema.jsonValue(),
                "source": source,
                "months": months,
                "october_2016_overlap": checks,
                "parquet_bytes": sum(path.stat().st_size for path in published.rglob("*.parquet")),
            }
            save_json(published / "_manifest.json", manifest)
            published.rename(output)
            return manifest
    finally:
        readings.unpersist()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DESTINATION)
    args = parser.parse_args()
    spark = session()
    try:
        result = build(spark, args.output)
        save_json(ROOT / "reports/spark_eda/open_bus_station_hourly.json", result)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
