"""Build the retrospective NYC station-hour data and verify the Parquet splits."""

import argparse
import hashlib
import json
import re
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from pyspark import StorageLevel
from pyspark.sql import Window
from pyspark.sql import functions as F

from .forecast_calendar import CALENDARS, features
from .rebalancing import NY, name_key, station_matches, trip_events
from .runtime import OUTPUT, ROOT, bounded_rows, save_json, session

HISTORY_START = date(2022, 12, 4)
TRAIN_START = date(2023, 1, 1)
VALIDATION_START = date(2025, 1, 1)
TEST_START = date(2026, 1, 1)
END = date(2026, 9, 28)
KEYS = ["station_id", "target_hour_utc"]
MONTH_KEYS = ["station_id", "local_month"]
REGION = "71"
COUNTS = ("departures", "arrivals")


def local_date(utc):
    return F.to_date(F.from_utc_timestamp(utc, NY))


def midnight(day):
    return F.to_utc_timestamp(day.cast("timestamp"), NY)


def available_months(years):
    by_geography = []
    for geography in ("NYC", "JC"):
        months = set()
        for year in years:
            source = OUTPUT / "trips" / geography / str(year)
            if not (source / "complete.json").is_file():
                raise ValueError(f"Missing completed trip input: {source}")
            for archive in json.loads((source / "archive_inventory.json").read_text()):
                for member in archive["files"]:
                    matches = re.findall(r"(?<!\d)(20\d{2})(0[1-9]|1[0-2])(?!\d)", member["member"])
                    if len(set(matches)) != 1:
                        raise ValueError(f"Unrecognized trip month in {member['member']}")
                    months.update(f"{y}-{m}" for y, m in matches)
        by_geography.append(months)
    return sorted(set.intersection(*by_geography))


def station_months(spark, start, end):
    paths = [
        str(ROOT / f"data/raw/station_status/citi_bike_stations_{year}.parquet")
        for year in range(start.year, end.year + 1)
    ]
    status = spark.read.parquet(*paths).where(
        (F.col("fetched_at") >= midnight(F.lit(start)))
        & (F.col("fetched_at") < midnight(F.lit(end)))
        & F.col("station_id").isNotNull()
    )
    return status.select(
        "station_id",
        F.date_format(F.from_utc_timestamp("fetched_at", NY), "yyyy-MM").alias("local_month"),
        F.col("region_id").cast("string").alias("region"),
        name_key(F.col("station_name")).alias("name_key"),
        "lat",
        "lon",
    ).distinct()


def build_base(spark, start, end, target):
    year_inputs = tuple(range(start.year - (start.month == 1), end.year + 1))
    archive_months = available_months(year_inputs)
    identity = station_months(spark, start, end).persist(StorageLevel.DISK_ONLY)
    events = (
        trip_events(spark, str(start), str(end), year_inputs)
        .withColumn("local_month", F.date_format(F.from_utc_timestamp("time", NY), "yyyy-MM"))
        .persist(StorageLevel.DISK_ONLY)
    )
    nyc = (
        identity.groupBy(*MONTH_KEYS)
        .agg(F.collect_set("region").alias("regions"))
        .where(F.col("regions") == F.array(F.lit(REGION)))
        .select(*MONTH_KEYS)
    )
    mapping = station_matches(events, identity, ("local_month",)).persist()
    mapped = (
        events.join(F.broadcast(mapping), ["local_month", "geography", "trip_id"], "left")
        .join(F.broadcast(nyc.withColumn("nyc", F.lit(True))), MONTH_KEYS, "left")
        .persist(StorageLevel.DISK_ONLY)
    )
    try:
        audit = bounded_rows(
            mapped.groupBy("local_month", "geography", "flow")
            .agg(
                F.count("*").alias("events"),
                F.count("station_id").alias("mapped_events"),
                F.count_if("nyc").alias("mapped_nyc_events"),
            )
            .orderBy("local_month", "geography", "flow")
        )
        labels = (
            mapped.where("nyc")
            .withColumn("target_hour_utc", F.date_trunc("hour", "time"))
            .groupBy(*KEYS)
            .agg(
                F.count_if(F.col("flow") == -1).alias("departures"),
                F.count_if(F.col("flow") == 1).alias("arrivals"),
            )
            .persist()
        )
        hours = (
            spark.read.parquet(str(OUTPUT / "canonical_station_hourly"))
            .where(
                (F.col("hour_utc") >= midnight(F.lit(start)))
                & (F.col("hour_utc") < midnight(F.lit(end)))
            )
            .select(
                "station_id",
                F.col("hour_utc").alias("target_hour_utc"),
                F.col("shortage").cast("boolean").alias("was_empty"),
                F.col("overflow").cast("boolean").alias("was_full"),
                F.col("readings").alias("status_readings"),
            )
            .withColumn(
                "local_month", F.date_format(F.from_utc_timestamp("target_hour_utc", NY), "yyyy-MM")
            )
            .join(F.broadcast(nyc), MONTH_KEYS, "left_semi")
            .drop("local_month")
        )
        # Show all hours on days with an observed station or mapped endpoint.
        days = (
            hours.select(*KEYS)
            .unionByName(labels.select(*KEYS))
            .select("station_id", local_date("target_hour_utc").alias("forecast_date_ny"))
            .distinct()
        )
        forecast = midnight(F.col("forecast_date_ny"))
        next_day = midnight(F.date_add("forecast_date_ny", 1))
        grid = days.withColumn("forecast_at_utc", forecast).withColumn(
            "target_hour_utc",
            F.explode(
                F.sequence(
                    forecast, next_day - F.expr("INTERVAL 1 HOUR"), F.expr("INTERVAL 1 HOUR")
                )
            ),
        )
        accepted = mapping.select(*MONTH_KEYS).distinct().withColumn("has_crosswalk", F.lit(True))
        base = (
            grid.join(hours, KEYS, "left")
            .join(labels, KEYS, "left")
            .withColumn("local_month", F.date_format("forecast_date_ny", "yyyy-MM"))
            .join(F.broadcast(accepted), MONTH_KEYS, "left")
            .withColumn("target_hour_ny", F.hour(F.from_utc_timestamp("target_hour_utc", NY)))
        )
        # Two instants have the same public trip clock during the autumn transition.
        repeated_hour = (next_day.cast("long") - forecast.cast("long") == 25 * 3600) & (
            F.col("target_hour_ny") == 1
        )
        covered = (
            F.col("has_crosswalk") & F.col("local_month").isin(archive_months) & ~repeated_hour
        )
        for count in COUNTS:
            base = base.withColumn(count, F.when(covered, F.coalesce(F.col(count), F.lit(0))))
        base = base.drop("has_crosswalk", "local_month").fillna(0, subset=["status_readings"])
        # Reconcile matched observations before coverage and repeated-hour masking.
        source_totals = [
            sum(row["mapped_nyc_events"] for row in audit if row["flow"] == flow)
            for flow in (-1, 1)
        ]
        label_totals = bounded_rows(labels.agg(*(F.sum(c).alias(c) for c in COUNTS)))[0]
        if source_totals != [label_totals[c] or 0 for c in COUNTS]:
            raise ValueError("NYC labels do not reconcile to mapped trip endpoints")
        base.repartition(48, "forecast_date_ny").write.mode("error").parquet(str(target))
        save_json(
            target / "_audit.json",
            {"inputs": year_inputs, "archive_months": archive_months, "endpoint_mapping": audit},
        )
        labels.unpersist()
    finally:
        identity.unpersist()
        events.unpersist()
        mapping.unpersist()
        mapped.unpersist()


def with_history(base):
    # Same station, weekday and local hour. A 7 to 28 day range selects exactly
    # the four matching dates, even if some rows are missing.
    history = (
        Window.partitionBy("station_id", F.dayofweek("forecast_date_ny"), "target_hour_ny")
        .orderBy(F.unix_date("forecast_date_ny"))
        .rangeBetween(-28, -7)
    )
    for count, noun in zip(COUNTS, ("departure", "arrival"), strict=True):
        base = (
            base.withColumn(f"{count}_mean_4w", F.avg(count).over(history))
            .withColumn(f"{count}_variance_4w", F.var_samp(count).over(history))
            .withColumn(f"{noun}_weeks_observed", F.count(count).over(history))
        )
    return base


def summarize(data):
    days = F.col("forecast_date_ny")
    invalid = (
        (F.col("departure_weeks_observed") > 4)
        | (F.col("arrival_weeks_observed") > 4)
        | F.col("station_id").isNull()
        | F.col("target_hour_utc").isNull()
        | (local_date("target_hour_utc") != days)
        | (F.col("forecast_at_utc") != midnight(days))
        | F.col("day_of_week").isNull()
        | (F.col("departures") < 0)
        | (F.col("arrivals") < 0)
    )
    return bounded_rows(
        data.groupBy("split")
        .agg(
            F.count("*").alias("rows"),
            F.countDistinct(F.struct(*KEYS)).alias("unique_keys"),
            F.min(days).alias("first_date"),
            F.max(days).alias("last_date"),
            F.countDistinct(days).alias("dates"),
            F.count_if(invalid).alias("invalid_rows"),
            F.count_if(F.col("departures").isNull()).alias("missing_departures"),
            F.count_if(F.col("arrivals").isNull()).alias("missing_arrivals"),
            F.count_if(F.col("departures") == 0).alias("zero_departures"),
            F.count_if(F.col("arrivals") == 0).alias("zero_arrivals"),
            F.count_if("was_empty").alias("observed_empty"),
            F.count_if("was_full").alias("observed_full"),
            *(F.sum(c).alias(c) for c in COUNTS),
        )
        .orderBy("first_date")
    )


def publish(spark, base_paths, output, start, end):
    if output.exists():
        raise FileExistsError(f"Build destination already exists: {output}")
    with TemporaryDirectory(prefix=f".{output.name}-", dir=output.parent) as folder:
        write_splits(spark, base_paths, Path(folder) / "dataset", output, start, end)


def write_splits(spark, base_paths, pending, output, start, end):
    base = spark.read.parquet(*(str(p) for p in base_paths))
    calendar = spark.createDataFrame(list(features(start, end)))
    day = F.col("forecast_date_ny")
    split = (
        F.when(day < VALIDATION_START, "train")
        .when(day < TEST_START, "validation")
        .otherwise("test")
    )
    data = (
        with_history(base)
        .where((day >= start) & (day < end))
        .join(F.broadcast(calendar), "forecast_date_ny")
        .withColumn("split", split)
    )
    (
        data.repartition(96, "split", "forecast_date_ny")
        .sortWithinPartitions("forecast_date_ny", "target_hour_utc", "station_id")
        .write.option("compression", "snappy")
        .partitionBy("split")
        .parquet(str(pending))
    )
    written = spark.read.parquet(str(pending))
    summary = summarize(written)
    expected = {
        name: (max(first, start), min(last, end))
        for name, first, last in (
            ("train", TRAIN_START, VALIDATION_START),
            ("validation", VALIDATION_START, TEST_START),
            ("test", TEST_START, END),
        )
        if max(first, start) < min(last, end)
    }
    if {row["split"] for row in summary} != expected.keys():
        raise ValueError(f"Unexpected splits: {summary}")
    for row in summary:
        first, last = expected[row["split"]]
        if (
            row["rows"] != row["unique_keys"]
            or row["invalid_rows"]
            or row["first_date"] != first
            or row["last_date"] != last - timedelta(days=1)
            or row["dates"] != (last - first).days
        ):
            raise ValueError(f"Split validation failed: {row}")
    save_json(
        pending / "manifest.json",
        {
            "purpose": "Retrospective historical backtest",
            "timezone": NY,
            "spark_version": spark.version,
            "schema": written.schema.jsonValue(),
            "input_manifest_sha256": hashlib.sha256(
                (ROOT / "reports/spark_eda/input_manifest.json").read_bytes()
            ).hexdigest(),
            "calendars_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(CALENDARS.glob("*.csv"))
            },
            "base_snapshots": [json.loads((p / "_audit.json").read_text()) for p in base_paths],
            "splits": summary,
            "parquet_bytes": sum(p.stat().st_size for p in pending.rglob("*.parquet")),
        },
    )
    pending.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    start, end = (date(2024, 7, 29), date(2024, 7, 30)) if args.development else (TRAIN_START, END)
    history_start = date(2024, 7, 1) if args.development else HISTORY_START
    work = args.output.with_name(args.output.name + ".stages")
    if args.output.exists():
        raise FileExistsError(f"Build destination already exists: {args.output}")
    work.mkdir(parents=True, exist_ok=True)
    spark = session()
    try:
        paths = []
        for year in range(history_start.year, end.year + 1):
            first, last = max(history_start, date(year, 1, 1)), min(end, date(year + 1, 1, 1))
            path = work / f"{first}_{last}"
            if not (path / "_audit.json").is_file():
                print(
                    f"Building station-hour base for {first} through {last} (exclusive)", flush=True
                )
                with TemporaryDirectory(prefix=".base-", dir=work) as folder:
                    pending = Path(folder) / "base"
                    build_base(spark, first, last, pending)
                    pending.rename(path)
            paths.append(path)
        print("Writing and validating Parquet splits", flush=True)
        publish(spark, paths, args.output, start, end)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
