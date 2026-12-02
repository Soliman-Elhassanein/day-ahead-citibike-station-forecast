"""Independently reconcile the Spark candidate Parquets with annual summaries."""

import json
from collections import Counter
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pyarrow.parquet as pq

from .rebalancing import CANDIDATE_THRESHOLD, CANDIDATES, END, MAX_GAP, NY, START
from .rebalancing_history import REPORT, WORK
from .runtime import save_json


def main():
    report = REPORT.parent
    history = json.loads(REPORT.read_text())
    assert len(history) == 11
    baseline = json.loads((report / "station_raw_profiles.json").read_text())
    assert sum(r["raw_readings"] for r in history) == sum(r["rows"] for r in baseline)
    totals = {}
    overlap = Counter()
    pilot_window_rows = set()
    start, end = (
        datetime.fromisoformat(day)
        .replace(tzinfo=ZoneInfo(NY))
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
        for day in (START, END)
    )
    for row in history:
        year = row["year"]
        if row["status"] != "scanned":
            assert year < 2019
            continue
        data = pq.ParquetDataset(WORK / str(year) / "candidates").read()
        seen = set()
        counts = Counter()
        from_limit = Counter()
        volume = Counter()
        for r in data.to_pylist():
            key = (r["station_id"], r["time"])
            assert key not in seen
            seen.add(key)
            assert (
                r["recorded_trip_events"] == r["padded_trip_events"] == r["net_recorded_trips"] == 0
            )
            assert 1 <= r["seconds"] <= MAX_GAP
            assert r["residual"] == r["bike_change"] == -r["dock_change"]
            assert r["bikes_after"] - r["bikes_before"] == r["residual"]
            assert r["docks_before"] - r["docks_after"] == r["residual"]
            assert abs(r["residual"]) >= CANDIDATE_THRESHOLD
            direction = "addition" if r["residual"] > 0 else "removal"
            counts[(r["month"], direction)] += 1
            volume[(r["month"], direction)] += abs(r["residual"])
            if r["bikes_before" if direction == "addition" else "docks_before"] == 0:
                from_limit[(r["month"], direction)] += 1
            if start <= r["time"] < end:
                overlap[direction] += 1
                pilot_window_rows.add((*key, r["residual"]))
        expected = [r for r in row["counts"] if r["threshold"] == CANDIDATE_THRESHOLD]
        assert len(seen) == row["candidate_total"]
        assert sum(counts.values()) == sum(r["buffered"] for r in expected)
        for r in expected:
            key = (r["month"], r["direction"])
            assert r["buffered"] == counts[key]
            assert r["from_empty_or_full"] == from_limit[key]
        totals[year] = {
            "addition": sum(n for (_, d), n in counts.items() if d == "addition"),
            "removal": sum(n for (_, d), n in counts.items() if d == "removal"),
            "from_empty": sum(n for (_, d), n in from_limit.items() if d == "addition"),
            "from_full": sum(n for (_, d), n in from_limit.items() if d == "removal"),
            "absolute_bike_change": sum(volume.values()),
            "july_absolute_bike_change": sum(
                n for (m, _), n in volume.items() if m.endswith("-07")
            ),
            "july_candidate_intervals": sum(n for (m, _), n in counts.items() if m.endswith("-07")),
        }
    out = {"annual": totals, "pilot_week_under_monthly_mapping": dict(overlap)}
    if (CANDIDATES / "_SUCCESS").exists():
        pilot = pq.ParquetDataset(CANDIDATES).read(columns=["station_id", "time", "residual"])
        pilot_rows = {(r["station_id"], r["time"], r["residual"]) for r in pilot.to_pylist()}
        out["pilot_row_agreement"] = {
            "matched": len(pilot_rows & pilot_window_rows),
            "pilot_only": len(pilot_rows - pilot_window_rows),
            "annual_only": len(pilot_window_rows - pilot_rows),
        }
    save_json(report / "rebalancing_reconciliation.json", out)
    print(
        f"Verified {sum(y['addition'] + y['removal'] for y in totals.values()):,} candidate rows."
    )


if __name__ == "__main__":
    main()
