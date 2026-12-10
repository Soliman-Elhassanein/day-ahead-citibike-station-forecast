"""Shared Spark configuration and bounded report output."""

import json
import os
import sys
import time
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import TimestampType

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data" / "interim" / "spark_eda"


def session(threads=12, memory="28g", gpu=False, python_daemon=True, configs=None):
    """Start local Spark with explicit memory, time and shuffle settings.

    With ``gpu=True`` the driver advertises the local NVIDIA GPU so
    TorchDistributor and xgboost.spark can train on it in local mode.
    ``python_daemon=False`` starts each Python worker as a fresh process
    instead of forking it from Spark's daemon, which avoids fork-after-thread
    deadlocks in long runs of GPU UDFs.
    ``configs`` adds builder settings, such as ``spark.eventLog.*`` for the
    benchmark harness.
    """
    os.environ["TZ"] = "UTC"
    time.tzset()
    java = list((ROOT / "data/tools").glob("jdk*/bin/java"))
    if "JAVA_HOME" not in os.environ and java:
        os.environ["JAVA_HOME"] = str(java[0].parent.parent)
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    # Python UDF workers must use this interpreter (and its packages), not PATH python3.
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    scratch = Path(
        os.environ.get(
            "CITIBIKE_SPARK_LOCAL_DIR", str(Path.home() / ".cache/citibike-spark/shuffle")
        )
    )
    scratch.mkdir(parents=True, exist_ok=True)
    builder = SparkSession.builder.master(f"local[{threads}]")
    for key, value in (configs or {}).items():
        builder = builder.config(key, value)
    if gpu:
        discovery = Path(__file__).with_name("gpu_discovery.sh")
        builder = (
            builder.config("spark.driver.resource.gpu.amount", "1")
            .config("spark.driver.resource.gpu.discoveryScript", str(discovery))
            .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        )
    spark = (
        builder.appName("CitiBike expanded-data exploration")
        .config("spark.driver.memory", memory)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "192")
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.local.dir", str(scratch))
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.python.use.daemon", str(python_daemon).lower())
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
