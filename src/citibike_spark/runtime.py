"""Shared Spark configuration and bounded report output."""

import json
import os
import time
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import TimestampType

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data" / "interim" / "spark_eda"


def session(threads=12, memory="28g"):
    """Start local Spark with explicit memory, time and shuffle settings."""
    os.environ["TZ"] = "UTC"
    time.tzset()
    java = list((ROOT / "data/tools").glob("jdk*/bin/java"))
    if "JAVA_HOME" not in os.environ and java:
        os.environ["JAVA_HOME"] = str(java[0].parent.parent)
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    scratch = Path(
        os.environ.get(
            "CITIBIKE_SPARK_LOCAL_DIR", str(Path.home() / ".cache/citibike-spark/shuffle")
        )
    )
    scratch.mkdir(parents=True, exist_ok=True)
    spark = (
        SparkSession.builder.master(f"local[{threads}]")
        .appName("CitiBike expanded-data exploration")
        .config("spark.driver.memory", memory)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "192")
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.local.dir", str(scratch))
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark


def save_json(path, value):
    """Write a small aggregate or metadata record atomically."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, default=str) + "\n")
    temporary.replace(path)


def bounded_rows(frame, limit=10000):
    """Enforce a strict driver-side row bound for summary tables."""
    # Format instants inside Spark: Python datetime collection can otherwise
    # display an instant in the host timezone even when SQL uses UTC.
    columns = [
        F.date_format(F.col(field.name), "yyyy-MM-dd'T'HH:mm:ss.SSSSSS'Z'").alias(field.name)
        if isinstance(field.dataType, TimestampType)
        else F.col(field.name)
        for field in frame.schema.fields
    ]
    rows = frame.select(*columns).limit(limit + 1).collect()
    if len(rows) > limit:
        raise ValueError(f"Summary exceeds driver limit of {limit} rows")
    return [r.asDict(recursive=True) for r in rows]
