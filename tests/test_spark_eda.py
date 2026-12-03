"""Boundary checks for source extraction, timestamp handling and outcome rules."""

import io
import json
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from pyspark.sql import functions as F
from pyspark.sql.types import (
    BooleanType,
    IntegerType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

from citibike_spark.archives import extract_archive
from citibike_spark.forecast_calendar import features
from citibike_spark.open_bus import hourly, normalize
from citibike_spark.rebalancing import inventory_intervals
from citibike_spark.rebalancing_history import add_trip_counts
from citibike_spark.runtime import bounded_rows, session
from citibike_spark.stations import station_hour
from citibike_spark.summaries import expected_prior_hours, merge_source_hours
from citibike_spark.training_data import with_history
from citibike_spark.trips import normalize_trips


class ArchiveTests(unittest.TestCase):
    def test_nested_zip_repeated_copy_and_distinct_parts(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            inner = io.BytesIO()
            with zipfile.ZipFile(inner, "w") as z:
                z.writestr("month/a.csv", "x,y\n1,2\n")
                z.writestr("a.csv", "x,y\n1,2\n")
                z.writestr("part2.csv", "x,y\n3,4\n")
            outer = root / "trips.zip"
            with zipfile.ZipFile(outer, "w") as z:
                z.writestr("nested.zip", inner.getvalue())
                z.writestr("__MACOSX/junk.csv", "bad")
            result = extract_archive(outer, root / "out")
            self.assertEqual(len(result["files"]), 2)
            self.assertEqual(len(result["packaging_duplicates_skipped"]), 1)
            self.assertEqual(extract_archive(outer, root / "out"), result)

    def test_flat_month_variant_is_not_counted_twice(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "2013.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("year/201306-data.csv", "x\n1\n2\n")
                z.writestr("year/6_June/201306-data_1.csv", "x\n1\n")
                z.writestr("year/6_June/201306-data_2.csv", "x\n2\n")
            result = extract_archive(p, Path(folder) / "out")
            self.assertEqual(len(result["files"]), 2)
            self.assertEqual(len(result["packaging_duplicates_skipped"]), 1)

    def test_old_extraction_cache_selects_split_month_without_reopening_zip(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            archive = root / "2013.zip"
            output = root / "out"
            output.mkdir()
            members = {
                "year/201306-data.csv": "x\n1\n2\n",
                "year/6_June/201306-data_1.csv": "x\n1\n",
                "year/6_June/201306-data_2.csv": "x\n2\n",
            }
            with zipfile.ZipFile(archive, "w") as z:
                for name, value in members.items():
                    z.writestr(name, value)
            files = []
            with zipfile.ZipFile(archive) as z:
                for info in z.infolist():
                    target = output / Path(info.filename).name
                    target.write_bytes(z.read(info))
                    files.append(
                        {
                            "path": str(target),
                            "member": info.filename,
                            "bytes": info.file_size,
                            "crc32": info.CRC,
                            "header": ["x"],
                        }
                    )
            marker = {
                "archive": str(archive),
                "identity": {
                    "bytes": archive.stat().st_size,
                    "mtime_ns": archive.stat().st_mtime_ns,
                },
                "version": 1,
                "files": files,
                "packaging_duplicates_skipped": [],
            }
            (output / "manifest.json").write_text(json.dumps(marker))
            with patch("citibike_spark.archives.zipfile.ZipFile", side_effect=AssertionError):
                result = extract_archive(archive, output)
            self.assertEqual(len(result["files"]), 2)
            self.assertEqual(len(result["packaging_duplicates_skipped"]), 1)
            self.assertEqual(result["version"], 2)

    def test_conflicting_same_name_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "trips.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("a/x.csv", "x\n1\n")
                z.writestr("b/x.csv", "x\n2\n")
            with self.assertRaisesRegex(ValueError, "Conflicting CSV"):
                extract_archive(p, Path(folder) / "out")


class ForecastCalendarTests(unittest.TestCase):
    def test_holidays_and_breaks_include_boundaries(self):
        january = list(features(date(2023, 1, 2), date(2023, 1, 4)))
        self.assertEqual(january[0]["days_until_next_holiday"], 0)
        self.assertGreater(january[1]["days_until_next_holiday"], 0)
        self.assertNotIn("is_holiday", january[0])
        summer = list(features(date(2026, 6, 26), date(2026, 6, 28)))
        self.assertEqual(summer[0]["days_until_next_summer_break"], 1)
        self.assertEqual(summer[1]["days_until_next_summer_break"], 0)
        self.assertEqual(january[0]["days_since_previous_large_break"], 0)
        self.assertEqual(january[1]["days_since_previous_large_break"], 1)
        fall = list(features(date(2026, 9, 9), date(2026, 9, 11)))
        self.assertEqual(fall[0]["days_until_next_summer_break"], 0)
        self.assertIsNone(fall[1]["days_until_next_summer_break"])
        self.assertNotIn("is_summer_break", fall[0])
        self.assertEqual(fall[1]["days_until_next_small_break"], 11)


class SparkRulesTests(unittest.TestCase):
    def test_open_bus_observed_outcomes_and_wall_clock(self):
        raw = self.spark.createDataFrame(
            [
                ("72", "A", day, "1", minute, pm, bikes, docks, "10", "40", "-74", "1", month)
                for day, minute, pm, bikes, docks, month in [
                    ("16-10-02", "15", "0", "0", "-1", "2016-10"),
                    ("16-10-02", "45", "0", "3", "-1", "2016-10"),
                    ("16-10-02", "30", "1", "4", "0", "2016-10"),
                    ("16-11-06", "30", "0", "8", "2", "2016-11"),
                ]
            ],
            "dock_id string, dock_name string, date string, hour string, minute string, pm string, "
            "avail_bikes string, avail_docks string, tot_docks string, _lat string, _long string, "
            "in_service string, source_month string",
        )
        rows = bounded_rows(hourly(normalize(raw)).orderBy("hour_local"))
        self.assertEqual([row["status_readings"] for row in rows], [2, 1, 1])
        self.assertEqual([row["was_empty"] for row in rows], [True, False, False])
        self.assertEqual([row["was_full"] for row in rows], [None, True, False])
        self.assertEqual(rows[0]["hour_utc"], "2016-10-02T05:00:00.000000Z")
        self.assertEqual(rows[1]["hour_utc"], "2016-10-02T17:00:00.000000Z")
        self.assertIsNone(rows[2]["hour_utc"])

    def test_history_uses_exact_matching_weeks_and_known_zero(self):
        target = date(2025, 1, 29)
        data = self.spark.createDataFrame(
            [
                ("s", target - timedelta(days=days), 9, departures, arrivals)
                for days, departures, arrivals in [
                    (35, 100, 100),
                    (28, 0, 4),
                    (21, None, None),
                    (14, 4, 2),
                    (7, 2, 3),
                    (6, 100, 100),
                    (0, 100, 100),
                ]
            ],
            "station_id string, forecast_date_ny date, target_hour_ny int, "
            "departures long, arrivals long",
        )
        row = with_history(data).where(F.col("forecast_date_ny") == target).first()
        self.assertEqual(row.departure_weeks_observed, 3)
        self.assertEqual(row.arrival_weeks_observed, 3)
        self.assertEqual(row.departures_mean_4w, 2.0)
        self.assertEqual(row.departures_variance_4w, 4.0)
        self.assertEqual(row.arrivals_mean_4w, 3.0)
        self.assertEqual(row.arrivals_variance_4w, 1.0)

    def test_rebalance_residual_and_poll_boundary(self):
        start = datetime(2025, 7, 14, tzinfo=timezone.utc)
        polls = self.spark.createDataFrame(
            [
                (
                    "station",
                    start + timedelta(seconds=seconds),
                    start + timedelta(seconds=seconds),
                    bikes,
                    20 - bikes,
                    0,
                    0,
                    20,
                    True,
                )
                for seconds, bikes in [(0, 0), (120, 6), (240, 1), (360, 3), (720, 8)]
            ],
            "station_id string, time timestamp, reported timestamp, bikes int, docks int, "
            "disabled_bikes int, disabled_docks int, capacity int, open boolean",
        )
        trips = self.spark.createDataFrame(
            [
                ("station", start + timedelta(seconds=seconds), flow)
                for seconds, flow in [(0, -1), (240, -1), (330, 1)]
            ],
            "station_id string, time timestamp, flow int",
        )
        result = inventory_intervals(polls, trips).orderBy("time").collect()
        self.assertEqual([row.recorded_trip_events for row in result], [0, 1, 1, 0])
        self.assertEqual([row.residual for row in result], [6, -4, 1, 5])
        self.assertEqual([row.eligible for row in result], [True, True, True, False])
        self.assertFalse(result[0].quiet_boundaries)

    def test_bucketed_trip_join_counts_exact_boundaries_without_fanout(self):
        start = datetime(2025, 7, 14, tzinfo=timezone.utc)
        jumps = self.spark.createDataFrame(
            [("2025-07", "s", start, start + timedelta(seconds=120), 7)],
            "month string, station_id string, prev_time timestamp, time timestamp, bike_change int",
        )
        events = self.spark.createDataFrame(
            [
                ("2025-07", "s", start + timedelta(seconds=offset), flow)
                for offset, flow in [
                    (-61, 1),
                    (-60, 1),
                    (0, 1),
                    (119, -1),
                    (120, 1),
                    (180, -1),
                    (181, 1),
                ]
            ],
            "month string, station_id string, time timestamp, flow int",
        )
        rows = add_trip_counts(jumps, events).collect()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].recorded_trip_events, 2)
        self.assertEqual(rows[0].padded_trip_events, 5)
        self.assertEqual(rows[0].residual, 7)

    @classmethod
    def setUpClass(cls):
        cls.spark = session(2)
        cls.spark.conf.set("spark.sql.shuffle.partitions", "2")

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def test_null_counts_and_unknown_operability_do_not_become_negatives(self):
        fields = [
            ("station_id", StringType()),
            ("fetched_at", TimestampType()),
            ("num_bikes_available", IntegerType()),
            ("num_docks_available", IntegerType()),
            ("num_bikes_disabled", IntegerType()),
            ("num_docks_disabled", IntegerType()),
            ("capacity", IntegerType()),
            ("is_installed", BooleanType()),
            ("is_renting", BooleanType()),
            ("is_returning", BooleanType()),
            ("station_status_last_reported", TimestampType()),
            ("station_information_fetched_at", TimestampType()),
            ("source", StringType()),
        ]
        schema = StructType([StructField(n, t, True) for n, t in fields])
        rows = [
            (
                "a",
                datetime(2025, 11, 2, 5, 1, tzinfo=timezone.utc),
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                "precise",
            ),
            (
                "a",
                datetime(2025, 11, 2, 6, 1, tzinfo=timezone.utc),
                0,
                4,
                0,
                0,
                4,
                True,
                True,
                True,
                None,
                None,
                "precise",
            ),
            (
                "a",
                datetime(2025, 11, 2, 6, 2, tzinfo=timezone.utc),
                1,
                3,
                0,
                0,
                4,
                True,
                True,
                True,
                None,
                None,
                "precise",
            ),
        ]
        out = station_hour(self.spark.createDataFrame(rows, schema)).orderBy("hour_utc").collect()
        local_hours = (
            station_hour(self.spark.createDataFrame(rows, schema))
            .select(F.hour(F.from_utc_timestamp("hour_utc", "America/New_York")).alias("h"))
            .collect()
        )
        self.assertEqual(sorted(r.h for r in local_hours), [1, 1])
        self.assertEqual(len(out), 2)  # Both repeated New York 01:00 hours survive.
        self.assertIsNone(out[0]["shortage"])
        self.assertIsNone(out[0]["operating_shortage"])
        self.assertEqual(out[1]["shortage"], 1)
        self.assertEqual(out[1]["operating_overflow"], 0)
        self.assertEqual(out[1]["readings"], 2)

    def test_report_instants_have_explicit_utc_suffix(self):
        frame = self.spark.sql("SELECT timestamp'2020-12-31 23:58:22' AS instant")
        self.assertEqual(bounded_rows(frame)[0]["instant"], "2020-12-31T23:58:22.000000Z")

    def test_prior_window_uses_dst_calendar_days(self):
        frame = self.spark.createDataFrame([("2025-03-16",), ("2025-11-09",)], ["day"])
        result = frame.select(expected_prior_hours(F.to_date("day")).alias("hours")).collect()
        self.assertEqual([r.hours for r in result], [335.0, 337.0])

    def test_annual_overlap_does_not_duplicate_observed_hours(self):
        numeric = [
            "readings",
            "precise_readings",
            "distinct_precise_poll_times",
            "valid_bike_readings",
            "valid_dock_readings",
            "shortage",
            "overflow",
            "operating_shortage",
            "operating_overflow",
            "negative",
            "both_zero",
            "not_operating",
            "unknown_operability",
            "stale_over_hour",
            "future_information",
            "temporary_id",
        ]
        a = dict.fromkeys(numeric, 0)
        a.update(
            station_id="a",
            hour_utc="2021-01-01 00:00:00",
            readings=2,
            shortage=0,
            precise_readings=2,
            distinct_precise_poll_times=2,
        )
        b = dict(a, readings=3, shortage=1)
        frame = self.spark.createDataFrame([a, b]).withColumn(
            "hour_utc", F.to_timestamp("hour_utc")
        )
        result = merge_source_hours(frame).collect()
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].source_file_hour_groups, 2)
        self.assertEqual(result[0].readings, 5)
        self.assertEqual(result[0].shortage, 1)

    def test_legacy_timestamps_and_station_ids_are_preserved(self):
        fields = [
            "starttime",
            "stoptime",
            "tripduration",
            "start station id",
            "end station id",
            "usertype",
            "_corrupt_record",
        ]
        schema = StructType([StructField(n, StringType(), True) for n in fields])
        raw = self.spark.createDataFrame(
            [
                (
                    "7/1/2015 1:02:03",
                    "7/1/2015 1:12:03",
                    "600",
                    "001",
                    "5329.03",
                    "Subscriber",
                    None,
                ),
                ("not-a-date", None, None, None, None, "Customer", None),
            ],
            schema,
        )
        rows = normalize_trips(raw).orderBy(F.col("started_local").asc_nulls_last()).collect()
        self.assertEqual(rows[0]["started_local"], datetime(2015, 7, 1, 1, 2, 3))
        self.assertEqual(rows[0]["start_station_id"], "001")
        self.assertEqual(rows[0]["end_station_id"], "5329.03")
        self.assertEqual(rows[0]["duration_seconds"], 600)
        self.assertEqual(rows[0]["user_type"], "member")
        self.assertIsNone(rows[1]["started_local"])


if __name__ == "__main__":
    unittest.main()
