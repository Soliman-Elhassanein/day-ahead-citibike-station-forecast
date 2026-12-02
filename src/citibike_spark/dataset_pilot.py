"""Audit hourly trip labels and the station-status join on a development date."""

from pyspark import StorageLevel
from pyspark.sql import functions as F

from .rebalancing import NY, station_matches, station_snapshots, trip_events
from .runtime import OUTPUT, ROOT, bounded_rows, save_json, session

START = "2024-07-01"
TARGET = "2024-07-29"
END = "2024-07-30"


def audit(spark):
    events = trip_events(spark, START, END, (2024,)).persist(StorageLevel.DISK_ONLY)
    status = station_snapshots(spark, START, END, 2024).select(
        "station_id", "name_key", "lat", "lon"
    )
    mapping = station_matches(events, status).persist()
    mapped = events.join(F.broadcast(mapping), ["geography", "trip_id"], "left").persist(
        StorageLevel.DISK_ONLY
    )
    coverage = bounded_rows(
        mapped.groupBy("geography", "flow")
        .agg(F.count("*").alias("events"), F.count("station_id").alias("mapped"))
        .orderBy("geography", "flow")
    )
    day_start = F.to_utc_timestamp(F.lit(TARGET).cast("timestamp"), NY)
    in_target_day = (F.col("time") >= day_start) & (
        F.col("time") < day_start + F.expr("INTERVAL 1 DAY")
    )
    target = mapped.where(in_target_day)
    historical = mapped.where(F.col("time") < day_start).dropna(subset=["station_id"])
    local_time = F.from_utc_timestamp("time", NY)
    historical = (
        historical.where(F.dayofweek(local_time) == 2)
        .withColumn("local_date", F.to_date(local_time))
        .withColumn("local_hour", F.hour(local_time))
        .groupBy("station_id", "local_date", "local_hour")
        .agg(
            F.count_if(F.col("flow") == -1).alias("departures"),
            F.count_if(F.col("flow") == 1).alias("arrivals"),
        )
        .groupBy("station_id", "local_hour")
        .agg(F.count("*").alias("weeks_with_mapped_trips"))
    )
    labels = (
        target.where(F.col("station_id").isNotNull())
        .withColumn("hour_utc", F.date_trunc("hour", "time"))
        .groupBy("station_id", "hour_utc")
        .agg(
            F.count_if(F.col("flow") == -1).alias("departures"),
            F.count_if(F.col("flow") == 1).alias("arrivals"),
        )
    )
    hours = (
        spark.read.parquet(str(OUTPUT / "canonical_station_hourly"))
        .withColumnRenamed("hour_utc", "time")
        .where(in_target_day)
        .select(
            "station_id",
            F.col("time").alias("hour_utc"),
            F.col("shortage").cast("boolean").alias("was_empty"),
            F.col("overflow").cast("boolean").alias("was_full"),
            F.col("readings").alias("status_readings"),
        )
    )
    # Keep counts null for keys with no mapped events until coverage is verified.
    joined = labels.join(hours, ["station_id", "hour_utc"], "full")
    summary = bounded_rows(
        joined.agg(
            F.count("*").alias("station_hours"),
            F.count("departures").alias("hours_with_mapped_trips"),
            F.count("status_readings").alias("hours_with_status"),
            F.count_if(
                F.col("departures").isNotNull() & F.col("status_readings").isNotNull()
            ).alias("hours_with_both"),
            F.sum("departures").alias("departures"),
            F.sum("arrivals").alias("arrivals"),
            F.count_if("was_empty").alias("observed_empty_hours"),
            F.count_if("was_full").alias("observed_full_hours"),
        )
    )[0]
    history_coverage = bounded_rows(
        joined.withColumn("local_hour", F.hour(F.from_utc_timestamp("hour_utc", NY)))
        .join(historical, ["station_id", "local_hour"], "left")
        .fillna(0, subset=["weeks_with_mapped_trips"])
        .groupBy("weeks_with_mapped_trips")
        .count()
        .orderBy("weeks_with_mapped_trips")
    )
    totals = {
        row["flow"]: {"events": row["events"], "mapped": row["mapped"]}
        for row in bounded_rows(
            target.groupBy("flow").agg(
                F.count("*").alias("events"), F.count("station_id").alias("mapped")
            )
        )
    }
    if (summary["departures"], summary["arrivals"]) != (totals[-1]["mapped"], totals[1]["mapped"]):
        raise ValueError("Joined counts do not reconcile to the mapped trip endpoints")
    if sum(row["count"] for row in history_coverage) != summary["station_hours"]:
        raise ValueError("Matching history changed the target row count")
    return {
        "mapping_start": START,
        "target_date_ny": TARGET,
        "coverage": coverage,
        "target_departure_events": totals[-1],
        "target_arrival_events": totals[1],
        "history_coverage": history_coverage,
        **summary,
    }


def main():
    spark = session()
    try:
        result = audit(spark)
        save_json(ROOT / "reports/spark_eda/dataset_pilot.json", result)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
