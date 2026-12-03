"""Export prepared splits without the forecast date and UTC timestamps."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .runtime import save_json, session

DATE_COLUMNS = ("forecast_date_ny", "forecast_at_utc", "target_hour_utc")


def export(spark, source, output):
    if output.exists():
        raise FileExistsError(output)
    manifest_path = source / "manifest.json"
    original = json.loads(manifest_path.read_text())
    source_rows = spark.read.option("pathGlobFilter", "*.parquet").parquet(str(source))
    if missing := set(DATE_COLUMNS) - set(source_rows.columns):
        raise ValueError(f"Missing source date columns: {sorted(missing)}")
    with TemporaryDirectory(prefix=f".{output.name}-", dir=output.parent) as folder:
        pending = Path(folder) / "dataset"
        projected = source_rows.drop(*DATE_COLUMNS)
        projected.write.partitionBy("split").parquet(str(pending), compression="snappy")
        written = spark.read.parquet(str(pending))
        if written.schema != projected.schema:
            raise ValueError("Written schema differs from the training projection")
        counts = {row["split"]: row["count"] for row in written.groupBy("split").count().collect()}
        if counts != {row["split"]: row["rows"] for row in original["splits"]}:
            raise ValueError("Written split counts differ from the source manifest")
        save_json(
            pending / "manifest.json",
            {
                **original,
                "purpose": "Retrospective training export",
                "schema": written.schema.jsonValue(),
                "parent_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
                "removed_columns": list(DATE_COLUMNS),
                "parquet_bytes": sum(part.stat().st_size for part in pending.rglob("*.parquet")),
            },
        )
        pending.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    spark = session()
    try:
        export(spark, args.source, args.output)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
