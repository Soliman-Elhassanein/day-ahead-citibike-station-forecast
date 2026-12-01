"""Spark profiles of every trip CSV, retaining geography and source year."""

import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

from pyspark.sql import functions as F
from pyspark.sql.types import StringType, StructField, StructType

from .archives import EXTRACT_VERSION, extract_archive
from .runtime import OUTPUT, ROOT, bounded_rows, save_json


def normalize_trips(raw):
    """Parse legacy/current schemas without using rider demographics."""
    names = {re.sub(r"[ _]", "", c.lower()): c for c in raw.columns}

    def value(*choices):
        name = next((names[c] for c in choices if c in names), None)
        if name is None:
            return F.lit(None).cast("string")
        column = F.trim(F.col(f"`{name}`"))
        return F.when(
            (column == "") | (F.upper(column) == "NULL") | (column == "\\N"),
            F.lit(None).cast("string"),
        ).otherwise(column)

    def timestamp(column):
        return F.coalesce(
            F.try_to_timestamp(column),
            F.try_to_timestamp(column, F.lit("M/d/yyyy H:mm:ss")),
            F.try_to_timestamp(column, F.lit("M/d/yyyy H:mm")),
            F.try_to_timestamp(column, F.lit("yyyy-MM-dd HH:mm:ss")),
        ).cast("timestamp_ntz")

    started = timestamp(value("startedat", "starttime"))
    ended = timestamp(value("endedat", "stoptime"))
    duration_raw = value("tripduration").try_cast("double")
    # Trip strings are local wall time, NOT UTC observations. DST-crossing
    # durations inferred from these strings are flagged by date and are not
    # presented as unambiguous elapsed time.
    elapsed = ended.cast("timestamp").cast("double") - started.cast("timestamp").cast("double")
    user = F.lower(value("membercasual", "usertype"))
    start_day = F.to_date(started)
    day_start = F.to_utc_timestamp(start_day.cast("timestamp"), "America/New_York")
    day_end = F.to_utc_timestamp(F.date_add(start_day, 1).cast("timestamp"), "America/New_York")
    selected = raw.select(
        started.alias("started_local"),
        ended.alias("ended_local"),
        F.coalesce(duration_raw, elapsed).alias("duration_seconds"),
        F.when(duration_raw.isNotNull(), "recorded")
        .otherwise("local_wall_clock_difference")
        .alias("duration_basis"),
        (duration_raw.isNull() & ((day_end.cast("long") - day_start.cast("long")) != 86400)).alias(
            "calculated_on_dst_day"
        ),
        value("startstationid").alias("start_station_id"),
        value("endstationid").alias("end_station_id"),
        value("startstationname").alias("start_station_name"),
        value("endstationname").alias("end_station_name"),
        value("startlat", "startstationlatitude").try_cast("double").alias("start_lat"),
        value("startlng", "startstationlongitude").try_cast("double").alias("start_lon"),
        value("endlat", "endstationlatitude").try_cast("double").alias("end_lat"),
        value("endlng", "endstationlongitude").try_cast("double").alias("end_lon"),
        F.when(user == "subscriber", "member")
        .when(user == "customer", "casual")
        .otherwise(user)
        .alias("user_type"),
        value("rideabletype").alias("bike_type"),
        value("rideid").alias("ride_id"),
        F.col("_corrupt_record").alias("corrupt_record"),
    )
    return selected


def trip_metrics():
    """Aggregate before any filtering; report invalid rows rather than erase them."""
    return [
        F.count("*").alias("rows"),
        F.sum(F.col("started_local").isNull().cast("long")).alias("bad_start_time"),
        F.sum(F.col("ended_local").isNull().cast("long")).alias("bad_end_time"),
        F.sum(F.col("duration_seconds").isNull().cast("long")).alias("duration_missing"),
        F.sum(F.col("calculated_on_dst_day").cast("long")).alias("inferred_duration_on_dst_day"),
        F.sum((F.col("duration_seconds") <= 0).cast("long")).alias("nonpositive_duration"),
        F.sum((F.col("duration_seconds") < 60).cast("long")).alias("under_minute"),
        F.sum((F.col("duration_seconds") > 86400).cast("long")).alias("over_day"),
        F.sum(F.col("start_station_id").isNull().cast("long")).alias("start_id_missing"),
        F.sum(F.col("end_station_id").isNull().cast("long")).alias("end_id_missing"),
        F.sum(F.col("corrupt_record").isNotNull().cast("long")).alias("malformed_csv"),
        F.sum(
            (~F.col("start_lat").between(40, 42) | ~F.col("start_lon").between(-75, -72)).cast(
                "long"
            )
        ).alias("start_coordinate_outside_broad_area"),
        F.min("started_local").alias("first_start_local"),
        F.max("started_local").alias("last_start_local"),
        F.expr("percentile_approx(duration_seconds,array(0.1,0.5,0.9,0.99),10000)").alias(
            "duration_seconds_quantiles"
        ),
    ]


def profile_trip_group(spark, archives, geography, source_year):
    """Process one source-year/geography; every schema group uses explicit strings."""
    target = OUTPUT / "trips" / geography / str(source_year)
    code = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    identity = {
        "code_sha256": code,
        "extract_version": EXTRACT_VERSION,
        "archives": [[p.name, p.stat().st_size, p.stat().st_mtime_ns] for p in archives],
    }
    marker = target / "complete.json"
    if marker.exists() and json.loads(marker.read_text())["identity"] == identity:
        print(f"trips {geography} {source_year}: reuse profile", flush=True)
        return
    marker.unlink(missing_ok=True)
    groups = defaultdict(list)
    inventory = []
    for archive in archives:
        extracted = extract_archive(archive)
        inventory.append(extracted)
        for file in extracted["files"]:
            groups[tuple(file["header"])].append(file["path"])
    save_json(target / "archive_inventory.json", inventory)
    # Persist only the narrow data required for subsequent summaries, on disk.
    stages = []
    for index, (header, paths) in enumerate(groups.items()):
        schema = StructType(
            [StructField(c, StringType(), True) for c in header]
            + [StructField("_corrupt_record", StringType(), True)]
        )
        raw = (
            spark.read.option("header", True)
            .option("mode", "PERMISSIVE")
            .option("multiLine", True)
            .option("nullValue", "\\N")
            .option("emptyValue", "")
            .schema(schema)
            .csv(paths)
        )
        clean = (
            normalize_trips(raw)
            .withColumn("geography", F.lit(geography))
            .withColumn("source_year", F.lit(source_year))
        )
        stage = target / f"normalized_{index}"
        clean.write.mode("overwrite").option("compression", "zstd").parquet(str(stage))
        stages.append(stage)
    frame = spark.read.parquet(*[str(s) for s in stages])
    profile = bounded_rows(frame.agg(*trip_metrics()))[0]
    profile.update(
        {
            "geography": geography,
            "source_year": source_year,
            "csv_files": sum(len(v) for v in groups.values()),
        }
    )
    save_json(target / "profile.json", profile)
    frame.groupBy(F.date_trunc("hour", "started_local").alias("hour_local")).agg(
        F.count("*").alias("departures")
    ).write.mode("overwrite").parquet(str(target / "hourly"))
    save_json(
        target / "monthly.json",
        bounded_rows(
            frame.groupBy(F.date_format("started_local", "yyyy-MM").alias("month"))
            .agg(F.count("*").alias("trips"))
            .orderBy("month")
        ),
    )
    save_json(
        target / "local_patterns.json",
        bounded_rows(
            frame.groupBy(
                F.dayofweek("started_local").alias("weekday"), F.hour("started_local").alias("hour")
            ).agg(F.count("*").alias("trips"))
        ),
    )
    save_json(
        target / "user_types.json",
        bounded_rows(frame.groupBy("user_type", "bike_type").agg(F.count("*").alias("trips"))),
    )
    for side in ["start", "end"]:
        frame.groupBy(
            F.year("started_local").alias("trip_year"),
            F.col(f"{side}_station_id").alias("trip_station_id"),
            F.col(f"{side}_station_name").alias("station_name"),
        ).agg(F.count("*").alias("trips")).write.mode("overwrite").parquet(
            str(target / f"{side}_stations")
        )
    # Repeated ride IDs in the modern schema are reported without dropping rows.
    duplicate_ids = frame.filter(F.col("ride_id").isNotNull()).groupBy("ride_id").count()
    save_json(
        target / "duplicate_ride_ids.json",
        bounded_rows(
            duplicate_ids.agg(
                F.sum(F.when(F.col("count") > 1, F.col("count") - 1).otherwise(0)).alias(
                    "extra_rows_with_repeated_ride_id"
                )
            )
        ),
    )
    save_json(marker, {"identity": identity, "schemas": [list(h) for h in groups]})
    print(f"trips {geography} {source_year}: {profile['rows']:,} rows", flush=True)


def profile_trips(spark, years=None):
    """NYC and JC remain separate throughout the exploration."""
    groups = defaultdict(list)
    for path in sorted((ROOT / "data/raw").glob("*.zip")):
        match = re.search(r"(20\d{2})", path.name)
        if not match:
            raise ValueError(f"Unrecognized trip archive {path}")
        year = int(match[1])
        if years and year not in years:
            continue
        groups[("JC" if path.name.startswith("JC-") else "NYC", year)].append(path)
    for (geography, year), archives in sorted(groups.items()):
        print(f"trips {geography} {year}: {len(archives)} archives", flush=True)
        profile_trip_group(spark, archives, geography, year)


def summarize_trips(spark):
    """Compare start-station ID/name coverage; name ambiguity is explicit."""
    groups = [p.parent for p in sorted((OUTPUT / "trips").glob("*/*/complete.json"))]
    save_json(
        OUTPUT / "summary/trip_yearly.json",
        [json.loads((p / "profile.json").read_text()) for p in groups],
    )
    for name in ["monthly", "local_patterns", "user_types"]:
        rows = []
        for p in groups:
            rows += [
                dict(r, geography=p.parent.name, source_year=int(p.name))
                for r in json.loads((p / f"{name}.json").read_text())
            ]
        save_json(OUTPUT / "summary" / f"trip_{name}.json", rows)
    matches = []
    for p in groups:
        if p.parent.name != "NYC" or not (OUTPUT / "stations" / p.name / "complete.json").exists():
            continue
        dim = spark.read.parquet(str(OUTPUT / "stations" / p.name / "identity"))
        trips = spark.read.parquet(str(p / "start_stations"))
        # Compare alternatives separately; never manufacture a combined ID/name join.
        for label, key in [
            ("raw_id", "station_id"),
            ("legacy_id", "legacy_id"),
            ("name", "station_name"),
        ]:
            mapping = (
                dim.filter(F.col(key).isNotNull())
                .groupBy(key)
                .agg(F.countDistinct("station_id").alias("raw_station_ids"))
            )
            trip_key = "station_name" if label == "name" else "trip_station_id"
            joined = trips.join(mapping, trips[trip_key] == mapping[key], "left")
            row = bounded_rows(
                joined.agg(
                    F.sum("trips").alias("trips"),
                    F.sum(F.when(F.col("raw_station_ids") == 1, F.col("trips")).otherwise(0)).alias(
                        "uniquely_matched_trips"
                    ),
                    F.sum(F.when(F.col("raw_station_ids") > 1, F.col("trips")).otherwise(0)).alias(
                        "ambiguous_trips"
                    ),
                )
            )[0]
            matches.append(dict(row, year=int(p.name), method=label))
    save_json(OUTPUT / "summary/trip_status_start_matches.json", matches)
