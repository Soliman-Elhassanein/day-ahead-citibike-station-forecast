<!-- History entry: 023; IBM step: 06; Created: 2026-12-02T19:39:33+00:00; Reason: Validate the station-hour join for the revised departure and arrival dataset -->

# 06 — Data Preparation: Hourly departures and arrivals

Status: Development join audit complete. [TODO] Publish and verify the final Parquet dataset and split manifest. Entry 021 describes the upstream Spark exploration files.

## Inputs and pilot

EXP-004 reconciles July 29, 2024 departures and arrivals against their separate source endpoints and tests the four-week same-local-hour join. The pilot retains status-only keys with null counts because missing matches and covered zero hours still need to be distinguished. It includes both archive geographies to measure match loss. It does not define the final NYC station population.

The calendar source manifest at `reports/spark_eda/forecast_calendar_sources.json` records the official OPM observed holiday schedule and NYC Public Schools calendars for school years 2022–23 through 2026–27. Local copies are fingerprinted. Use citywide scheduled closures and the proposed 1-day, 2–3-day, and 4+-day groups. Use the first and last school dates to define a separate summer flag. Normalized calendar rows and boundary checks remain open.

## Full-build requirements

- Establish a dated NYC station population and crosswalk. Count starts and ends at their own station and timestamp. Report matched, unmatched and ambiguous endpoints separately, and preserve unknown labels for unresolved coverage. The 2024 pilot mapped station identifiers using the whole slice and does not establish midnight availability.
- Distinguish public file availability from trip event time. A retrospective archive snapshot can use the four exact matching weeks as historical evidence. A midnight-as-of snapshot requires a timely source or a release-aware feature rule. Keep the two meanings explicit in the manifest.
- Retain station ID for joins and keys, calendar columns and four-week trip statistics as specified, and observed empty/full flags for evaluation. The source trip clocks are local and have no UTC offset. Treat ambiguous repeated-hour trip labels as unresolved unless independent evidence identifies the corresponding instant. Keep UTC status keys.
- Proposed split bounds are 2023–2024 train, 2025 validation, and January through September 27, 2026 test. Use forecast date in New York. Use Spark to write one versioned Parquet dataset partitioned by split. Check row key uniqueness, date boundaries, null and zero coverage, and trip-count reconciliation before releasing the version.
