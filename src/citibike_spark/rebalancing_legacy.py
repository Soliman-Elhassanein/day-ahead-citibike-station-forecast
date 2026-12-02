"""Find gaps in bicycle trajectories in archives with persistent bicycle IDs."""

import json
from collections import defaultdict

from pyspark import StorageLevel
from pyspark.sql import Window
from pyspark.sql import functions as F

from .runtime import OUTPUT, ROOT, bounded_rows, save_json, session
from .trips import normalize_trips

REPORT = ROOT / "reports/spark_eda/rebalancing_legacy.json"


def load_trips(spark):
    by_header = defaultdict(list)
    groups = []
    for index in sorted((OUTPUT / "trips").glob("*/*/archive_inventory.json")):
        files = [
            part
            for archive in json.loads(index.read_text())
            for part in archive["files"]
            if any(c.lower().replace(" ", "") == "bikeid" for c in part["header"])
        ]
        if files:
            groups.append(
                {"group": str(index.parent.relative_to(OUTPUT / "trips")), "csv_parts": len(files)}
            )
        for part in files:
            by_header[tuple(part["header"])].append(part["path"])
    frames = []
    for header, paths in by_header.items():
        bike = next(c for c in header if c.lower().replace(" ", "") == "bikeid")
        raw = spark.read.option("header", True).option("multiLine", True).csv(paths)
        # The older schemas have no ride_id. Pass the bicycle identifier through
        # the same string-cleaning logic and label it as a bicycle ID here.
        raw = raw.withColumn("ride_id", F.col(bike)).withColumn("_corrupt_record", F.lit(None))
        frames.append(
            normalize_trips(raw).select(
                F.regexp_replace(F.col("ride_id"), r"\.0+$", "").alias("bike_id"),
                "started_local",
                "ended_local",
                "start_station_id",
                "end_station_id",
                "start_lat",
                "start_lon",
                "end_lat",
                "end_lon",
            )
        )
    combined = frames[0]
    for frame in frames[1:]:
        combined = combined.unionByName(frame)
    clean = combined.where(
        F.col("bike_id").rlike(r"^[0-9]+$") & (F.col("ended_local") > F.col("started_local"))
    ).distinct()
    return clean, groups


def inspect_gaps(trips):
    order = Window.partitionBy("bike_id").orderBy("started_local", "ended_local")
    result = trips
    for key in ("ended_local", "end_station_id", "end_lat", "end_lon"):
        result = result.withColumn("previous_" + key, F.lag(key).over(order))
    prior_end = F.max("ended_local").over(order.rowsBetween(Window.unboundedPreceding, -1))
    result = result.withColumn("latest_prior_end", prior_end)
    seconds = F.timestamp_diff("SECOND", "previous_ended_local", "started_local")
    distance = F.sqrt(
        ((F.col("start_lat") - F.col("previous_end_lat")) * 111_200) ** 2
        + ((F.col("start_lon") - F.col("previous_end_lon")) * 84_400) ** 2
    )
    local = F.col("started_local")
    month, day = F.month(local), F.dayofmonth(local)
    dst = (F.dayofweek(local) == 1) & (
        ((month == 3) & day.between(8, 14)) | ((month == 11) & (day <= 7))
    )
    return (
        result.withColumn("year", F.year("started_local"))
        .withColumn("seconds", seconds)
        .withColumn("distance_m", distance)
        .withColumn(
            "usable",
            F.coalesce(
                ~dst
                & (F.to_date(local) == F.to_date("previous_ended_local"))
                & (F.col("previous_ended_local") == F.col("latest_prior_end"))
                & seconds.between(120, 7200)
                & F.col("start_station_id").isNotNull()
                & F.col("previous_end_station_id").isNotNull()
                & distance.isNotNull(),
                F.lit(False),
            ),
        )
    )


def main():
    spark = session(6, "10g")
    try:
        trips, groups = load_trips(spark)
        gaps = inspect_gaps(trips).persist(StorageLevel.DISK_ONLY)
        candidate = (
            F.col("usable")
            & (F.col("start_station_id") != F.col("previous_end_station_id"))
            & (F.col("distance_m") >= 150)
        )
        rows = bounded_rows(
            gaps.groupBy("year")
            .agg(
                F.count("*").alias("usable_source_rides"),
                F.count_if("usable").alias("comparable_pairs_up_to_2h"),
                F.count_if(candidate & (F.col("seconds") <= 900)).alias("gaps_up_to_15m"),
                F.count_if(candidate & (F.col("seconds") <= 3600)).alias("gaps_up_to_1h"),
                F.count_if(candidate).alias("gaps_up_to_2h"),
            )
            .orderBy("year")
        )
        gaps.where(candidate).select(
            "year",
            "previous_ended_local",
            "started_local",
            "previous_end_station_id",
            "start_station_id",
            "seconds",
            "distance_m",
        ).write.mode("overwrite").partitionBy("year").parquet(
            str(OUTPUT / "rebalancing_legacy_gaps")
        )
        save_json(REPORT, {"archive_groups": groups, "annual": rows})
        print(rows, flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
