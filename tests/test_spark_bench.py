"""Boundary checks for the Spark benchmark harness."""

import json
import tempfile
import time
import unittest
from pathlib import Path

from pyspark.sql import functions as F

from citibike_spark import spark_bench
from citibike_spark.runtime import save_json, session


def _stage_completed(stage_id, tasks, submitted):
    return {
        "Event": "SparkListenerStageCompleted",
        "Stage Info": {
            "Stage ID": stage_id,
            "Number of Tasks": tasks,
            "Submission Time": submitted,
            "Completion Time": submitted + 1_000,
        },
    }


def _task_end(stage_id, read_bytes, write_bytes, run_ms, spilled=0):
    return {
        "Event": "SparkListenerTaskEnd",
        "Stage ID": stage_id,
        "Task Metrics": {
            "Shuffle Read Metrics": {"Remote Bytes Read": read_bytes, "Local Bytes Read": 0},
            "Shuffle Write Metrics": {"Shuffle Bytes Written": write_bytes},
            "Memory Bytes Spilled": spilled,
            "Disk Bytes Spilled": 0,
            "Executor Run Time": run_ms,
        },
    }


class StageMetricsTests(unittest.TestCase):
    def test_aggregates_window_and_skips_partial_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            # Spark 4 nests the events file inside an eventlog_v2_* directory.
            log = Path(folder) / "eventlog_v2_local-1" / "events_1_local-1"
            log.parent.mkdir()
            with log.open("w") as handle:
                for event in (
                    _stage_completed(3, 2, 5_000),  # submitted before the window
                    _stage_completed(5, 4, 20_000),
                    _task_end(3, 999, 999, 1),
                    _task_end(5, 100, 50, 10),
                    _task_end(5, 200, 60, 30, spilled=7),
                ):
                    handle.write(json.dumps(event) + "\n")
                handle.write('{"Event": "SparkListenerTaskEnd", "Stage ID": 5, "Task Met')
            stages = spark_bench.stage_metrics(folder, 15_000, 30_000)
            self.assertEqual([stage["stage_id"] for stage in stages], [5])
            stage = stages[0]
            self.assertEqual(stage["tasks"], 4)
            self.assertEqual(stage["shuffle_read_bytes"], 300)
            self.assertEqual(stage["shuffle_write_bytes"], 110)
            self.assertEqual(stage["memory_bytes_spilled"], 7)
            self.assertEqual(stage["executor_run_ms_p50"], 20)
            self.assertEqual(stage["executor_run_ms_max"], 30)

    def test_no_stages_in_window_returns_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "eventlog_v2_local-1" / "events_1_local-1"
            log.parent.mkdir()
            with log.open("w") as handle:
                handle.write(json.dumps(_stage_completed(3, 2, 5_000)) + "\n")
            self.assertEqual(spark_bench.stage_metrics(folder, 50_000, 60_000), [])


class FileAndReportTests(unittest.TestCase):
    def test_dir_stats_counts_part_files_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "part-00000-abc.parquet").write_bytes(b"abc")
            (root / "nested").mkdir()
            (root / "nested" / "part-00001-abc.parquet").write_bytes(b"ab")
            (root / "_SUCCESS").write_bytes(b"")
            (root / ".part-00000-abc.parquet.crc").write_bytes(b"x")
            self.assertEqual(spark_bench._dir_stats(root), (2, 5))

    def test_load_report_resumes_and_fills_header(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            report = spark_bench._load_report(path, {"experiment": "EXP-043", "purpose": "one"})
            report["runs"]["a"] = {"arm": "test"}
            save_json(path, report)
            reloaded = spark_bench._load_report(
                path, {"experiment": "EXP-043", "purpose": "two", "extra": 1}
            )
            self.assertEqual(reloaded["runs"]["a"], {"arm": "test"})
            self.assertEqual(reloaded["purpose"], "one")  # recorded values are not overwritten
            self.assertEqual(reloaded["extra"], 1)  # missing header keys are filled


class ShardSubsetTests(unittest.TestCase):
    def test_train_shards_subset_is_deterministic_and_sorted(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("part-00002.parquet", "part-00000.parquet", "part-00001.parquet"):
                (root / name).write_bytes(b"x")
            first = spark_bench._train_shards(2, root=root)
            second = spark_bench._train_shards(2, root=root)
            self.assertEqual(first, second)
            self.assertEqual([p.name for p in first], ["part-00000.parquet", "part-00001.parquet"])

    def test_train_shards_rejects_more_than_available(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "part-00000.parquet").write_bytes(b"x")
            with self.assertRaises(ValueError):
                spark_bench._train_shards(2, root=root)


class SparkHarnessTests(unittest.TestCase):
    def test_scan_job_reads_target_columns(self):
        spark = session(threads=2, memory="2g")
        try:
            with tempfile.TemporaryDirectory() as folder:
                target = Path(folder) / "shards"
                frame = spark.range(50_000).select(
                    F.col("id").cast("float").alias("departures"),
                    F.col("id").cast("float").alias("arrivals"),
                )
                frame.write.mode("overwrite").parquet(str(target))
                result = spark_bench.job_runner(spark, sorted(target.glob("*.parquet")), "scan")()
                self.assertEqual(result, {"rows": 50_000})
        finally:
            spark.stop()

    def test_stage_metrics_from_a_real_session_event_log(self):
        with tempfile.TemporaryDirectory() as folder:
            events = Path(folder) / "events"
            events.mkdir()
            spark = session(
                threads=2,
                memory="2g",
                configs={
                    "spark.eventLog.enabled": "true",
                    "spark.eventLog.dir": str(events),
                    "spark.eventLog.compress": "false",
                },
            )
            try:
                frame = spark.range(100_000).select((F.col("id") % 97).alias("key"), F.col("id"))
                aggregate = frame.groupBy("key").agg(F.sum("id").alias("total"))
                started = time.time()
                groups = aggregate.count()
                ended = time.time()
                self.assertEqual(groups, 97)
                stages = spark_bench.stage_metrics(events, started * 1000 - 500, ended * 1000 + 500)
                self.assertTrue(stages)
                shuffled = sum(
                    stage["shuffle_read_bytes"] + stage["shuffle_write_bytes"] for stage in stages
                )
                self.assertGreater(shuffled, 0)
                self.assertGreater(stages[0]["tasks"], 0)
            finally:
                spark.stop()


if __name__ == "__main__":
    unittest.main()
