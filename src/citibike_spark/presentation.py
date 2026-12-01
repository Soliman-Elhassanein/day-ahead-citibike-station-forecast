"""Package bounded Spark aggregates into a reviewable report and notebooks."""

import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

from .runtime import OUTPUT, ROOT, save_json

REPORT = ROOT / "reports/spark_eda"


def package_report():
    """Validate completed scopes and copy only aggregate evidence into Git."""
    station_markers = sorted((OUTPUT / "stations").glob("*/complete.json"))
    trip_markers = sorted((OUTPUT / "trips").glob("*/*/complete.json"))
    if len(station_markers) != 11 or len(trip_markers) != 26:
        raise ValueError(
            f"Incomplete inputs: {len(station_markers)} station years, "
            f"{len(trip_markers)} geography/year trip groups"
        )
    summaries = {p.stem: json.loads(p.read_text()) for p in (OUTPUT / "summary").glob("*.json")}
    required = [
        "station_yearly",
        "station_monthly",
        "station_local_patterns",
        "station_missing_system_hours",
        "station_coverage",
        "station_14day",
        "station_persistence",
        "supplemental_station_sources",
        "trip_yearly",
        "trip_monthly",
        "trip_local_patterns",
        "trip_user_types",
        "trip_status_start_matches",
    ]
    if set(required) - summaries.keys():
        raise ValueError(f"Missing aggregate tables: {set(required) - summaries.keys()}")
    profiles = []
    for marker in station_markers:
        year = int(marker.parent.name)
        profiles.extend(
            dict(row, source_year=year)
            for row in json.loads((marker.parent / "raw_profile.json").read_text())
        )
    summaries["station_raw_profiles"] = profiles
    inventories, duplicates = [], []
    for marker in trip_markers:
        entries = json.loads((marker.parent / "archive_inventory.json").read_text())
        inventories.extend(entries)
        duplicates.append(
            dict(
                geography=marker.parent.parent.name,
                source_year=int(marker.parent.name),
                **json.loads((marker.parent / "duplicate_ride_ids.json").read_text())[0],
            )
        )
    if len(inventories) != 178:
        raise ValueError(f"Expected 178 raw trip archives, got {len(inventories)}")
    summaries["trip_duplicate_ride_ids"] = duplicates
    summaries["trip_packaging"] = [
        {
            "archive": x["archive"],
            "csv_files_selected": len(x["files"]),
            "variants_excluded": len(x["packaging_duplicates_skipped"]),
        }
        for x in inventories
    ]
    if sum(p["rows"] for p in profiles) != sum(x["readings"] for x in summaries["station_yearly"]):
        raise ValueError(
            "Station raw counts do not reconcile to canonical hourly source-row totals"
        )
    footer_rows = sum(
        pq.ParquetFile(json.loads(p.read_text())["input"]).metadata.num_rows
        for p in station_markers
    )
    if sum(p["rows"] for p in profiles) != footer_rows:
        raise ValueError("Spark station counts differ from independent Parquet footer counts")
    for row in summaries["station_14day"]:
        for key in ["share_at_least_90pct", "share_all_hours"]:
            if row[key] is not None and not 0 <= row[key] <= 1:
                raise ValueError("Coverage probability outside [0,1]")
    for name, rows in summaries.items():
        save_json(REPORT / (name + ".json"), rows)
    inputs = []
    for x in inventories:
        inputs.append(
            {
                "path": x["archive"],
                **x["identity"],
                "selected_csv_members": [
                    {k: f[k] for k in ["member", "bytes", "crc32"]} for f in x["files"]
                ],
            }
        )
    for p in station_markers:
        d = json.loads(p.read_text())
        inputs.append({"path": str(Path(d["input"]).relative_to(ROOT)), **d["identity"]})
    save_json(REPORT / "input_manifest.json", inputs)
    prepared = []
    for directory in ["canonical_station_hourly", "station_coverage"]:
        for path in sorted((OUTPUT / directory).rglob("*.parquet")):
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            prepared.append(
                {
                    "path": str(path.relative_to(ROOT)),
                    "bytes": path.stat().st_size,
                    "sha256": digest,
                }
            )
    save_json(REPORT / "prepared_station_manifest.json", prepared)
    runtimes = {p.stem: json.loads(p.read_text()) for p in OUTPUT.glob("runtime_*.json")}
    save_json(REPORT / "runtime.json", runtimes)
    counts = {
        "station_raw_rows": sum(x["rows"] for x in profiles),
        "observed_station_hours": sum(x["station_hours"] for x in summaries["station_yearly"]),
        "trip_rows": sum(x["rows"] for x in summaries["trip_yearly"]),
        "trip_archives": len(inventories),
        "station_annual_files": len(station_markers),
    }
    save_json(REPORT / "counts.json", counts)
    fingerprints = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(REPORT.glob("*.json"))
        if p.name != "fingerprints.json"
    }
    save_json(REPORT / "fingerprints.json", fingerprints)
    write_overview(summaries, counts)
    print("Packaged full-run Spark evidence:", counts, flush=True)


def write_overview(tables, counts):
    """Write measured facts with source and denominator qualifications."""

    def pct(value):
        return "unknown" if value is None else f"{100 * value:.2f}%"

    lines = [
        "# Expanded-data Spark exploration",
        "",
        "Full-data exploratory run for EXP-001. All table calculations run in Spark; "
        "the notebooks plot only bounded aggregates. No model, time split, data-quality "
        "threshold or final station population was selected.",
        "",
        f"- Annual station files: {counts['station_annual_files']}; "
        f"{counts['station_raw_rows']:,} raw records.",
        f"- Combined observed raw-station/UTC-hour keys: {counts['observed_station_hours']:,}.",
        f"- Trip archives: {counts['trip_archives']}; {counts['trip_rows']:,} observed "
        "CSV rows after excluding documented alternate packaging variants.",
        "",
        "Station summaries are feed-wide and can include New Jersey. Trip geography is "
        "kept separate. Raw historical station IDs are not assumed to identify the same "
        "physical station across every era. The 2026 annual station file ends September 27; "
        "the October supplement is a different source.",
        "",
        "## Main findings",
        "",
        "- Later station history is present, but coverage is not uninterrupted. "
        "The gap table below measures missing system hours rather than inferring "
        "completeness from downloaded file counts.",
        "- Capacity and operating flags are absent from 2016 through 2018. "
        "Observation cadence and raw station IDs also change across eras; annual "
        "outcome rates are not directly comparable without accounting for these changes.",
        "- Downloaded JC archives contain no July 2022 trip observations. "
        "The NYC monthly sequence has no missing month between its observed endpoints.",
        "- A historical station crosswalk is needed before joining trip features to "
        "status labels. Matching a name alone is not proof of physical identity.",
        "",
        "## Observed station outcomes",
        "",
        "Rates are fractions of observed hours with a valid reading of that outcome. "
        "The operational view additionally requires installed/renting/returning flags to "
        "be true at a qualifying reading. Unknown flags do not become negatives. "
        "No row exclusion rule was adopted.",
        "",
        "| UTC year | Raw station IDs | Observed station-hours | Shortage | Overflow | "
        "Operational shortage | Operational overflow |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in tables["station_yearly"]:
        lines.append(
            f"| {row['year']} | {row['stations']:,} | {row['station_hours']:,} | "
            f"{pct(row['shortage_rate'])} | {pct(row['overflow_rate'])} | "
            f"{pct(row['operating_shortage_rate'])} | "
            f"{pct(row['operating_overflow_rate'])} |"
        )
    gaps = {row["year"]: 0 for row in tables["station_yearly"]}
    for row in tables["station_missing_system_hours"]:
        gaps[row["year"]] = gaps.get(row["year"], 0) + 1
    overlap = sum(row["hours_with_multiple_source_files"] for row in tables["station_yearly"])
    lines += [
        "",
        "## Coverage and measurement limits",
        "",
        "System-wide missing UTC hours between each year's observation endpoints:",
        "",
        "| UTC year | Missing system hours |",
        "|---|---:|",
        *[f"| {year} | {count:,} |" for year, count in sorted(gaps.items())],
        "",
        f"Hours represented in multiple annual files: {overlap:,}; these are merged into "
        "one observed hour, retaining source row counts. This is not raw-row deduplication.",
        "",
        "Fourteen-day history coverage uses all local calendar days between a raw "
        "station ID's observed endpoints, including zero-observation days. Expected hours "
        "account for DST. The first fourteen lifetime days are excluded. The 90% "
        "threshold is descriptive, not a chosen inclusion rule.",
        "",
        "| Year | Eligible calendar station-days | At least 90% prior hours | All prior hours |",
        "|---|---:|---:|---:|",
    ]
    for row in tables["station_14day"]:
        lines.append(
            f"| {row['year']} | {row['eligible_calendar_station_days']:,} | "
            f"{pct(row['share_at_least_90pct'])} | {pct(row['share_all_hours'])} |"
        )
    for row in tables["trip_status_start_matches"]:
        if row["year"] == 2025:
            lines += [
                "",
                f"2025 NYC trip-start matching by {row['method']}: "
                f"{pct(row['uniquely_matched_trips'] / row['trips'])} uniquely matched, "
                f"{pct(row['ambiguous_trips'] / row['trips'])} ambiguous. "
                "These are source-year diagnostics, not accepted model joins.",
            ]
    lines += [
        "",
        "## Trip source rows",
        "",
        "These are observed source rows, not guaranteed unique rides. Modern repeated "
        "ride IDs are measured separately. Legacy exact-row duplicates have not been "
        "exhaustively audited. No old one-minute/24-hour cleaning rule is silently reused. "
        "NYC 2013, JC 2015 and 2026 are partial years; use actual monthly tables before comparing growth.",
        "",
        "| Geography | Source year | Rows | Invalid start times | Missing start IDs | Under 1 minute | Over 1 day |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in tables["trip_yearly"]:
        lines.append(
            f"| {row['geography']} | {row['source_year']} | {row['rows']:,} | "
            f"{row['bad_start_time']:,} | {row['start_id_missing']:,} | "
            f"{row['under_minute']:,} | {row['over_day']:,} |"
        )
    for geo in ["NYC", "JC"]:
        months = sorted(
            {
                row["month"]
                for row in tables["trip_monthly"]
                if row["geography"] == geo and row["month"]
            }
        )
        lower, upper = (
            int(months[0][:4]) * 12 + int(months[0][5:]) - 1,
            int(months[-1][:4]) * 12 + int(months[-1][5:]) - 1,
        )
        expected = {f"{n // 12:04d}-{n % 12 + 1:02d}" for n in range(lower, upper + 1)}
        lines += [
            "",
            f"{geo}: {len(months)} observed months; absent months between "
            f"the observed endpoints: {sorted(expected - set(months))}.",
        ]
    lines += [
        "",
        "## Identity, timing and leakage",
        "",
        "- ID, legacy-ID and name matches are separate diagnostics. Ambiguous names/IDs "
        "are not accepted as final joins; current_station_id is a hindsight field.",
        "- Before August 2019, legacy-hourly poll times do not establish order within an hour. "
        "Repeated precise poll keys are measured separately from rounded timestamps.",
        "- Stale reports can describe idle or offline stations; neither is assumed from age alone. "
        "Capacity and operational flags are missing in older periods; source-level nulls are recorded.",
        "- Trip strings are New York wall time; inferred durations beginning on DST-change "
        "days are flagged. Future arrivals/destinations are not available at midnight.",
        "- Data from the forecast day, future metadata and transformations fitted using "
        "future periods must not enter features. This run fits no transformations or models.",
        "- Persistence rates use exact UTC lags, with observed-pair denominators; they are "
        "descriptive associations, not validation scores. Source-year boundary pairs are incomplete.",
        "- Supplemental Parquet sources remain separate because their timing, station IDs "
        "and reuse terms differ. Source counts do not resolve missingness or licence questions.",
        "",
        "## Reproduction and evidence",
        "",
        "Run the commands in the repository README. input_manifest.json records every selected "
        "archive/CSV member, sizes and ZIP CRCs, plus annual station input identities. "
        "Existing cryptographic raw-file fingerprints are in the study artifact manifest; "
        "the expanded trip ZIPs are not all separately SHA-256 fingerprinted. runtime.json "
        "records Spark/Python/Java and resource settings. fingerprints.json pins the aggregate "
        "JSON tables. Quantiles use Spark percentile_approx and are approximate.",
        "prepared_station_manifest.json records SHA-256 hashes for the local canonical "
        "hourly and coverage Parquet snapshot. Spark raw station counts are also checked "
        "against independent Parquet footer row counts.",
        "",
        "The updated notebooks are notebooks/citibike.ipynb and notebooks/station_status.ipynb. "
        "Earlier DuckDB notebook versions remain in Git history before this change. "
        "No sealed evaluation partition exists yet; select evaluation periods and metrics "
        "before modeling, without using future model-performance results.",
        "",
    ]
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "README.md").write_text("\n".join(lines))


if __name__ == "__main__":
    package_report()
