<!-- History entry: 021; IBM step: 06; Created: 2026-12-01T15:21:27+00:00; Reason: Spark exploration materializes schema-normalized trip rows and observed station-hour tables; document these reversible exploration derivations and their limits. -->

# 06 — Data Preparation: Spark exploration products

Status: Exploration derivations and full-run validation completed under EXP-001. These are descriptive caches, not an approved model-ready training dataset.

## Inputs and immutable raw data

Use all 178 inventoried trip ZIPs, all eleven Kaggle station files (2016–2026), and inspect the already-local supplemental Parquet sources separately. Raw data remain unchanged and Git-ignored. The main annual 2026 status source ends September 27. Input filenames, archive member sizes/CRCs and raw identities are recorded in per-source cache manifests and the final aggregate report input manifest. Existing raw cryptographic fingerprints remain in the artifact manifest.

## Explicit derivations

- Extract nested monthly ZIPs using streaming temporary files. Ignore OS metadata. Prefer annual month-folder split CSVs when flat monthly variants of that same month coexist; retain every selected part and record the excluded alternative. Identical basename/size/CRC copies are packaging duplicates; conflicting copies fail. This does not assert that every input row is a unique ride.
- Reuse only successfully extracted, identity-matched inputs. The version-1-to-version-2 extraction cache migration changes member selection only, retaining previously CRC-verified bytes.
- Read each trip header group using explicit string schemas and normalize names into typed event fields. Convert empty/NULL/\N markers to null. Preserve station codes as strings. Exclude rider demographics from the analytical schema. Retain member/casual and bike type as trip categories.
- Keep trip times as New York local wall time (TIMESTAMP_NTZ); do not claim an unambiguous UTC instant for every historical string. Prefer recorded tripduration where supplied; otherwise report a local wall-clock difference, flagging trips beginning on DST transition days. This is not an exhaustive correction of all DST-crossing trips.
- Retain rows before choosing cleaning rules. Report invalid dates, missing IDs, bad coordinates, under-minute, nonpositive and over-day durations. Measure repeated modern ride IDs without dropping them; exhaustive exact legacy-row deduplication remains unresolved.
- Group status readings by original station_id and UTC hour. Shortage/overflow are any valid nonnegative bike/dock measurement equal to zero. A target is null if no valid reading of that quantity exists. Operationally-qualified outcomes require all installed/renting/returning flags true; absent flags remain unknown.
- Keep source/region quality breakdowns, negative/both-zero/capacity/staleness/future-metadata checks and precise poll-key repeats. Do not treat legacy rounded hourly timestamps as independent exact poll times or infer a last reading within a rounded hour. No quality exclusion or imputation is applied.
- Merge the same station/UTC-hour key across annual source files, using maxima for any-reading outcomes and retaining source-row totals plus an overlap indicator. Raw rows/polls are not thereby deduplicated.
- Derive New York local hour, weekday and calendar day from UTC status hours while retaining UTC keys. Include zero-observation calendar days between raw-ID endpoints in the 14-day diagnostic; expected hours account for DST. This is retrospective exploration of raw-ID lifetimes, not a deployed entity-presence feature.
- Compare raw ID, legacy ID and name matching as separate diagnostics, recording ambiguity. Do not adopt these diagnostic joins as a final historical station crosswalk or use current_station_id as a predictor.
- Keep NYC and JC trip data separate. Station-feed aggregates are explicitly source-wide; NYC-only population selection and historical ID continuity still require rules. Supplements have different clocks and stay separate from the annual station panels.

## Storage, verification and reproducibility

Reusable logic: src/citibike_spark/. Native Linux shuffle defaults to ~/.cache/citibike-spark/shuffle, overridable with CITIBIKE_SPARK_LOCAL_DIR. Ignored data/interim/spark_eda contains normalized per-geography/year trip Parquet, per-source-year hourly status/identity Parquet, canonical observed hourly status and station coverage products. Spark uses UTC, bounded driver summaries and explicit runtime/resource settings. Java is checksum-pinned; Python dependencies are pinned.

Per-year successful-cache markers contain input size/mtime and producer code fingerprints. The report packages bounded aggregate evidence and checks full scope and count reconciliation. The full run reconciled 3,900,245,113 raw station records to source footers and canonical reading counts, producing 129,925,403 observed hour keys. Prepared station snapshot fingerprints are ART-030; aggregate evidence ART-031; executed notebooks ART-032–ART-033. Full-run verification is recorded in reports/spark_eda/verification.md.

## Partitioning, leakage and remaining decisions

No train/validation/test split, scaling, learned imputation, class balancing or model fitting was performed. No sealed evaluation partition exists yet. No exploration threshold is adopted as an inclusion rule. Before modeling, predeclare periods, measures, baselines and success criteria; build features from records actually available before midnight; separately timestamp departure and arrival events; use cutoff-safe station metadata and identity rules. Missing labels remain unknown.

Next: review the completed coverage/quality evidence, then agree modeling population, time splits and measurement rules before producing training data. A dated historical station crosswalk is needed before trip-derived features are joined to status labels.

## Candidate feature set discussed with the owner

These are proposed features, not implemented or owner-approved model choices. One row would describe a station and a target hour in the next 24 hours, with one midnight New York cutoff shared by that forecast day.

- Target calendar: hour, weekday, weekend, month and holiday.
- Latest pre-cutoff bike/dock counts, occupancy relative to valid historical capacity, and age of the last reading.
- Trailing 1/6/24-hour inventory mean/min/max/variability; prior 1/7/14-day observed empty/full shares and time since the last observed event.
- The target local hour one and two weeks earlier, with missing indicators and explicit DST handling.
- Completed departure and arrival event counts, net arrivals, trailing windows and historical matching-hour summaries. A departure before cutoff does not make its later arrival available.
- Coverage, missing flags, stale reading age and operating status. Missing hours remain unknown, never assumed non-events.

Historical capacity/location, nearby-station effects and weather forecasts are later candidates after identity and source checks. Observed future weather cannot stand in for a forecast available at midnight. Labels use tomorrow's observations; features use only pre-cutoff evidence.

The machine has an NVIDIA RTX 5070 Ti with 16 GB VRAM. GPU acceleration was discussed as a future option, not enabled. NVIDIA's 26.10 plugin support list reaches Spark 4.2.0, while this run pins 4.3.0: https://docs.nvidia.com/cudf-spark/latest/getting-started/on-premise.html . A separate compatible environment and representative correctness/performance benchmark are needed before changing the runtime. GPU training remains a model-dependent option.

## Exploratory rebalancing residuals

EXP-002 uses a week-specific name and coordinate mapping, short poll intervals, opposite bike and dock changes, and trip-timing screens. The detailed derivation and parameters are in src/citibike_spark/rebalancing.py and EXP-002. This retrospective signal has no confirmed operator labels. Point-in-time mapping and trip delivery timestamps must be checked before using it as a forecasting feature.

EXP-003 retains month-specific identity mapping and percentile coordinate checks. A minute-bucket join prunes candidate-event pairs, followed by exact boundaries and a one-minute buffer. Per-year candidate Parquet is local. Legacy trajectory gaps and supplemental clock checks stay separate from short-window candidates. No feature or target choice is adopted from this run.
