"""Assign whole forecast dates to seeded random splits in a published snapshot."""

import argparse
import hashlib
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from pyspark.sql import functions as F

from .runtime import bounded_rows, save_json, session
from .training_data import summarize


def resplit(spark, source, output, seed):
    manifest_path = source / "manifest.json"
    original = json.loads(manifest_path.read_text())
    summaries = original["splits"]
    first = min(date.fromisoformat(row["first_date"]) for row in summaries)
    last = max(date.fromisoformat(row["last_date"]) for row in summaries)
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    Random(seed).shuffle(days)
    edge = int(len(days) * 0.70)
    middle = edge + int(len(days) * 0.15)
    rules = dict.fromkeys(days[:edge], "train")
    rules.update(dict.fromkeys(days[edge:middle], "validation"))
    rules.update(dict.fromkeys(days[middle:], "test"))
    assignments = spark.createDataFrame(list(rules.items()), "forecast_date_ny date, split string")
    data = spark.read.option("pathGlobFilter", "*.parquet").parquet(str(source)).drop("split")
    with TemporaryDirectory(prefix=f".{output.name}-", dir=output.parent) as folder:
        pending = Path(folder) / "dataset"
        (
            data.join(F.broadcast(assignments), "forecast_date_ny")
            .repartition(96, "split", "forecast_date_ny")
            .sortWithinPartitions("forecast_date_ny", "target_hour_utc", "station_id")
            .write.option("compression", "snappy")
            .partitionBy("split")
            .parquet(str(pending))
        )
        written = spark.read.parquet(str(pending))
        summary = summarize(written)
        actual = {
            row["forecast_date_ny"]: row["split"]
            for row in bounded_rows(written.select("forecast_date_ny", "split").distinct())
        }
        per_date = written.select("forecast_date_ny", "split").distinct().count()
        if actual != rules or per_date != len(rules):
            raise ValueError("Written split assignments differ from the planned date allocation")
        if Counter(rules.values()) != {row["split"]: row["dates"] for row in summary}:
            raise ValueError("Unexpected dates per split")
        for row in summary:
            if row["invalid_rows"] or row["rows"] != row["unique_keys"]:
                raise ValueError(f"Invalid split: {row}")
        for key in (
            "rows",
            "departures",
            "arrivals",
            "missing_departures",
            "missing_arrivals",
            "zero_departures",
            "zero_arrivals",
            "observed_empty",
            "observed_full",
        ):
            if sum(row[key] or 0 for row in summary) != sum(row[key] or 0 for row in summaries):
                raise ValueError(f"Totals differ for {key}")
        save_json(
            pending / "manifest.json",
            {
                **original,
                "purpose": "Retrospective random-date split",
                "schema": written.schema.jsonValue(),
                "parent_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
                "allocation": {
                    "unit": "New York forecast date",
                    "seed": seed,
                    "target_fractions": [0.70, 0.15, 0.15],
                    "date_assignments": {str(day): rules[day] for day in sorted(rules)},
                },
                "splits": summary,
                "parquet_bytes": sum(p.stat().st_size for p in pending.rglob("*.parquet")),
            },
        )
        pending.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    spark = session()
    try:
        resplit(spark, args.source, args.output, args.seed)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
