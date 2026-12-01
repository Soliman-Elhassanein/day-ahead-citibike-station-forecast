"""Additional Spark diagnostics over hourly products and separate supplements."""

from pyspark.sql import Window
from pyspark.sql import functions as F

from .runtime import OUTPUT, ROOT, bounded_rows, save_json


def diagnostics(spark):
    """Compute exact-time outcome persistence and recheck every local supplement."""
    # Refresh timestamp-only aggregates in the source profiles after explicit
    # UTC serialization; all numeric full-scan quality evidence is retained.
    import json

    for marker in sorted((OUTPUT / "stations").glob("*/complete.json")):
        metadata = json.loads(marker.read_text())
        raw = spark.read.parquet(metadata["input"])
        times = bounded_rows(
            raw.groupBy("source", "region_id").agg(
                F.min("fetched_at").alias("first_poll"), F.max("fetched_at").alias("last_poll")
            )
        )
        lookup = {(x["source"], x["region_id"]): x for x in times}
        path = marker.parent / "raw_profile.json"
        rows = json.loads(path.read_text())
        for row in rows:
            match = lookup[(row["source"], row["region_id"])]
            row.update(first_poll=match["first_poll"], last_poll=match["last_poll"])
        save_json(path, rows)
    result = []
    for p in sorted((OUTPUT / "stations").glob("*/hourly")):
        if not (p.parent / "complete.json").exists():
            continue
        year = int(p.parent.name)
        hourly = spark.read.parquet(str(p)).filter(F.col("station_id").isNotNull())
        hourly = hourly.withColumn("epoch_hour", F.col("hour_utc").cast("long"))
        for lag in [1, 24]:
            window = (
                Window.partitionBy("station_id")
                .orderBy("epoch_hour")
                .rangeBetween(-lag * 3600, -lag * 3600)
            )
            paired = hourly.withColumn("prior_shortage", F.max("shortage").over(window))
            paired = paired.withColumn("prior_overflow", F.max("overflow").over(window))
            for outcome in ["shortage", "overflow"]:
                rows = bounded_rows(
                    paired.filter(
                        F.col(outcome).isNotNull() & F.col("prior_" + outcome).isNotNull()
                    )
                    .groupBy("prior_" + outcome)
                    .agg(F.count("*").alias("paired_hours"), F.avg(outcome).alias("outcome_rate"))
                )
                result += [dict(row, year=year, lag_hours=lag, outcome=outcome) for row in rows]
    save_json(OUTPUT / "summary/station_persistence.json", result)
    # Sources have different clocks/IDs. Do not merge them into the annual panels.
    supplements = []
    for p in sorted((ROOT / "data/external").rglob("*.parquet")):
        frame = spark.read.parquet(str(p))
        clock = next(
            c
            for c in ["fetched_at", "committed_at_utc", "times", "last_updated"]
            if c in frame.columns
        )
        station = "station_id" if "station_id" in frame.columns else "station_ids"
        # Comptroller's last_updated is an integer epoch in some exports.
        time = F.col(clock)
        if dict(frame.dtypes)[clock] in ["bigint", "int", "double"]:
            time = F.timestamp_seconds(time)
        row = bounded_rows(
            frame.agg(
                F.count("*").alias("rows"),
                F.countDistinct(station).alias("station_codes"),
                F.min(time).alias("first"),
                F.max(time).alias("last"),
                F.sum(F.col("num_bikes_available").isNull().cast("long")).alias("missing_bikes"),
                F.sum(F.col("num_docks_available").isNull().cast("long")).alias("missing_docks"),
            )
        )[0]
        supplements.append(
            dict(row, path=str(p.relative_to(ROOT)), clock=clock, station_field=station)
        )
    save_json(OUTPUT / "summary/supplemental_station_sources.json", supplements)
    print("Persistence and supplemental-source diagnostics complete", flush=True)
