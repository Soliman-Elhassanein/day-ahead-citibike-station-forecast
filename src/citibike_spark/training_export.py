"""Export prepared splits without the forecast date and UTC timestamps."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from pyspark.sql import functions as F

from .runtime import save_json, session
from .training_data import COUNTS, summarize

DATE_COLUMNS = ("forecast_date_ny", "forecast_at_utc", "target_hour_utc")


def export(spark, source, output, known_targets_only=False):
    if output.exists():
        raise FileExistsError(output)
    manifest_path = source / "manifest.json"
    original = json.loads(manifest_path.read_text())
    source_rows = spark.read.option("pathGlobFilter", "*.parquet").parquet(str(source))
    if missing := set(DATE_COLUMNS) - set(source_rows.columns):
        raise ValueError(f"Missing source date columns: {sorted(missing)}")
    summaries = original["splits"]
    if known_targets_only:
        source_rows = source_rows.dropna(subset=COUNTS)
        summaries = summarize(source_rows)
        if any(row["invalid_rows"] or row["rows"] != row["unique_keys"] for row in summaries):
            raise ValueError("Invalid station-hour keys in the filtered source")
    with TemporaryDirectory(prefix=f".{output.name}-", dir=output.parent) as folder:
        pending = Path(folder) / "dataset"
        projected = source_rows.drop(*DATE_COLUMNS)
        projected.write.partitionBy("split").parquet(str(pending), compression="snappy")
        written = spark.read.parquet(str(pending))
        if written.schema != projected.schema:
            raise ValueError("Written schema differs from the training projection")
        counts = written.groupBy("split").agg(
            F.count("*").alias("rows"),
            *(F.count_if(F.col(target).isNull()).alias(f"missing_{target}") for target in COUNTS),
        )
        expected = {
            row["split"]: (row["rows"], *(row[f"missing_{target}"] for target in COUNTS))
            for row in summaries
        }
        if {row[0]: tuple(row[1:]) for row in counts.collect()} != expected:
            raise ValueError("Written split counts differ from the selected source rows")
        save_json(
            pending / "manifest.json",
            {
                **original,
                "purpose": "Retrospective training export",
                "schema": written.schema.jsonValue(),
                "parent_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
                "removed_columns": list(DATE_COLUMNS),
                "known_targets_only": known_targets_only,
                "splits": summaries,
                "parquet_bytes": sum(part.stat().st_size for part in pending.rglob("*.parquet")),
            },
        )
        pending.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--known-targets-only", action="store_true")
    args = parser.parse_args()
    spark = session()
    try:
        export(spark, args.source, args.output, known_targets_only=args.known_targets_only)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
