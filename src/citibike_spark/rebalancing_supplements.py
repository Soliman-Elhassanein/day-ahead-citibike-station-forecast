"""Audit whether supplemental snapshots can show short inventory changes."""

from pyspark.sql import Window
from pyspark.sql import functions as F

from .runtime import ROOT, bounded_rows, save_json, session


def audit(spark, path):
    data = spark.read.parquet(str(path))
    clock = next(c for c in ("committed_at_utc", "last_updated", "times") if c in data.columns)
    station = "station_ids" if clock == "times" else "station_id"
    observations = data.select(
        F.col(station).alias("id"),
        F.col(clock).cast("timestamp").alias("time"),
        F.struct(
            F.col("num_bikes_available").alias("bikes"),
            F.col("num_docks_available").alias("docks"),
        ).alias("state"),
    ).dropna(subset=["id", "time"])
    grouped = (
        observations.groupBy("id", "time")
        .agg(F.min("state").alias("state"), F.max("state").alias("last_state"))
        .withColumn("agrees", F.col("state") == F.col("last_state"))
    )
    order = Window.partitionBy("id").orderBy("time")
    for field in ("time", "agrees", "state"):
        grouped = grouped.withColumn("prev_" + field, F.lag(field).over(order))
    ordered = grouped.where(F.col("prev_time").isNotNull())
    seconds = F.col("time").cast("double") - F.col("prev_time").cast("double")
    bikes = F.col("state.bikes") - F.col("prev_state.bikes")
    docks = F.col("state.docks") - F.col("prev_state.docks")
    valid = F.col("agrees") & F.col("prev_agrees")
    for state in ("state", "prev_state"):
        valid = valid & (F.col(state + ".bikes") >= 0) & (F.col(state + ".docks") >= 0)
    mirrored = valid & (bikes == -docks)
    metrics = [F.count("*").alias("adjacent_intervals")]
    for limit in (180, 900):
        short = seconds.between(1, limit)
        metrics.extend(
            [
                F.count_if(valid & short).alias(f"usable_up_to_{limit}s"),
                F.count_if(mirrored & short & (bikes >= 5)).alias(f"raw_addition_up_to_{limit}s"),
                F.count_if(mirrored & short & (bikes <= -5)).alias(f"raw_removal_up_to_{limit}s"),
            ]
        )
    row = bounded_rows(ordered.agg(*metrics))[0]
    return dict(row, source=str(path.relative_to(ROOT)), clock=clock)


def main():
    spark = session(4, "5g")
    try:
        records = [
            audit(spark, path) for path in sorted((ROOT / "data/external").rglob("*.parquet"))
        ]
        save_json(ROOT / "reports/spark_eda/rebalancing_supplements.json", records)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
