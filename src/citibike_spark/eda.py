"""Run Spark exploration; all full-scale computations execute in Spark."""

import argparse
import platform
import time

from .diagnostics import diagnostics
from .runtime import OUTPUT, save_json, session
from .stations import profile_stations
from .summaries import summarize_stations
from .trips import profile_trips, summarize_trips


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage",
        choices=["stations", "station-summary", "trips", "trip-summary", "diagnostics", "all"],
        default="all",
    )
    parser.add_argument("--years", nargs="+", type=int)
    parser.add_argument("--threads", type=int, default=12)
    parser.add_argument("--memory", default="28g")
    args = parser.parse_args()
    spark = session(args.threads, args.memory)
    start = time.time()
    save_json(
        OUTPUT / f"runtime_{args.stage}.json",
        {
            "spark": spark.version,
            "python": platform.python_version(),
            "java": spark.sparkContext._jvm.java.lang.System.getProperty("java.version"),
            "master": spark.sparkContext.master,
            "timezone": spark.conf.get("spark.sql.session.timeZone"),
            "shuffle_partitions": spark.conf.get("spark.sql.shuffle.partitions"),
            "driver_memory": spark.sparkContext.getConf().get("spark.driver.memory"),
            "local_dir": spark.sparkContext.getConf().get("spark.local.dir"),
            "arguments": vars(args),
        },
    )
    try:
        if args.stage in ["stations", "all"]:
            profile_stations(spark, args.years)
        if args.stage in ["station-summary", "all"]:
            summarize_stations(spark)
        if args.stage in ["trips", "all"]:
            profile_trips(spark, args.years)
        if args.stage in ["trip-summary", "all"]:
            if len(list((OUTPUT / "stations").glob("*/complete.json"))) != 11:
                raise ValueError("Trip/status matching requires all eleven station profiles")
            if len(list((OUTPUT / "trips").glob("*/*/complete.json"))) != 26:
                raise ValueError("Trip summaries require all 26 geography/year groups")
            summarize_trips(spark)
        if args.stage in ["diagnostics", "all"]:
            if len(list((OUTPUT / "stations").glob("*/complete.json"))) != 11:
                raise ValueError("Diagnostics require all eleven station profiles")
            diagnostics(spark)
        print(f"{args.stage} completed in {time.time() - start:.1f}s", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
