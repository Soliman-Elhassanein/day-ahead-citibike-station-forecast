<!-- History entry: 023; IBM step: 06; Created: 2026-12-02T19:39:33+00:00; Reason: Validate the station-hour join for the revised departure and arrival dataset -->

# 06 — Data Preparation: Hourly departures and arrivals

Status: Version 001 published and verified in EXP-005. Entry 021 documents the upstream Spark exploration products. Entry 021 describes the upstream Spark exploration files.

## Inputs and pilot

EXP-004 reconciles July 29, 2024 departures and arrivals against their separate source endpoints and tests the four-week same-local-hour join. The pilot retains status-only keys with null counts because missing matches and covered zero hours still need to be distinguished. It includes both archive geographies to measure match loss. It does not define the final NYC station population.

The calendar source manifest at `reports/spark_eda/forecast_calendar_sources.json` records the official OPM observed holiday schedule and NYC Public Schools calendars for school years 2022–23 through 2026–27. Local copies are fingerprinted. Use citywide scheduled closures and the proposed 1-day, 2–3-day, and 4+-day groups. Use the first and last school dates to define a separate summer flag. Version 001 uses the curated calendar rows and verified date boundaries described below.

## Full-build requirements

- Establish a dated NYC station population and crosswalk. Count starts and ends at their own station and timestamp. Report matched, unmatched and ambiguous endpoints separately, and preserve unknown labels for unresolved coverage. The 2024 pilot mapped station identifiers using the whole slice and does not establish midnight availability.
- Distinguish public file availability from trip event time. A retrospective archive snapshot can use the four exact matching weeks as historical evidence. A midnight-as-of snapshot requires a timely source or a release-aware feature rule. Keep the two meanings explicit in the manifest.
- Retain station ID for joins and keys, calendar columns and four-week trip statistics as specified, and observed empty/full flags for evaluation. The source trip clocks are local and have no UTC offset. Treat ambiguous repeated-hour trip labels as unresolved unless independent evidence identifies the corresponding instant. Keep UTC status keys.
- Split bounds are 2023–2024 train, 2025 validation, and January through September 27, 2026 test. Use forecast date in New York. Use Spark to write one versioned Parquet dataset partitioned by split. Check row key uniqueness, date boundaries, null and zero coverage, and trip-count reconciliation before releasing the version.

## Version 001 build rules

- **Population.** Use station-months with a reported NYC District region (71) and no conflicting known region that month. Build all local-day hours when the station has a status observation or a matched trip endpoint on that date. This is a retrospective population. Missing region evidence and station-ID changes can reduce coverage. The region names are defined by the [Citi Bike region feed](https://gbfs.citibikenyc.com/gbfs/en/system_regions.json).
- **Crosswalk and counts.** Match within the local month by normalized name and coordinates within 50 m, and accept a trip station ID and archive geography only when there is one matching status station ID. Count flows from both archives at confirmed NYC stations to preserve cross-border endpoints. Check starts and ends separately and reconcile the grouped totals to mapped endpoints. Leave counts unknown where the station-month has no accepted crosswalk or either trip archive is missing. A covered station-hour with no matched departures or arrivals has a zero for that count. A zero means zero matched records under this coverage rule. Unresolved trip endpoints can still lead to undercounting.
- **Calendar and daylight saving.** Use the curated federal holidays and school closure dates under `src/citibike_spark/calendars/`. Categorize each listed citywide closure by inclusive calendar-day length and omit school-specific or remote-instruction days. Measure distances in New York dates with zero during an applicable closure. Summer runs from the day after the last scheduled school day through the day before reopening. Generate 23, 24, or 25 UTC target hours between consecutive local midnights. Keep both UTC keys in the repeated fall hour and leave their trip counts unknown because the trip timestamps do not carry an offset.
- **History and outcome timing.** Use up to four prior matching local weekdays and hours, with December 2022 for the first history. Include covered zero counts. Compute the sample variance with at least two weeks and store the count of observed weeks for each direction. Retain canonical empty/full flags and status reading counts from the target hour. Those fields are evaluation metadata. Station ID is a join and reporting key.
- **Splits.** Use all dates in 2023–2024 for train, 2025 for validation, and January 1 through September 27, 2026 for test. The first dates in validation and test can use earlier matching weeks from the preceding split. No model or fitted preprocessing was used. The monthly crosswalk and public trip archive are retrospective, so this snapshot cannot establish real-time availability.

## Published snapshot and checks

Version 001 contains 65,600,025 unique station-hour rows across 1,366 dates, in 276 Snappy Parquet files totaling 871,887,091 bytes. The local public-archive run took about 8 minutes on the prepared inputs. Spark reconciled each annual flow through the matched endpoint aggregation and checked every persisted split's keys, date bounds, and row counts. DuckDB independently checked the persisted date bounds and totals, all seven daylight-saving transitions, and 4,352 prior-week feature rows across split boundaries. The run retains 1,812,156 unknown trip-count pairs. The report and local manifest contain the split counts and provenance.

The trip import counts records in the normalized source snapshot. It retains the small number of repeated ride IDs noted in the upstream archive audit, including 512 extra NYC-archive records on April 30, 2026, eight with conflicting endpoint fields. The dataset also cannot attribute unresolved trips to stations or prove that historical counts were available at the issue time.

## Version 002 random allocation

The owner changed the split rule to random allocation across years. EXP-006 assigns whole forecast dates with seed 42 and a 70% / 15% / 15% target. Version 002 preserves the schema, features, labels and 2023–September 2026 date range of version 001. This allocation allows training-row history to use counts from held-out dates, so it is a retrospective mixed-date experiment.
