# EXP-001 verification

Completed on 2026-12-01 using local Spark 4.3.0, Java 21 and Python 3.14.8. Full scans use all selected source rows; no raw-row sample or model fit was used.

## Full-run checks

- 178 trip archive inputs, 26 geography/year groups and eleven completed annual station profiles.
- 3,900,245,113 Spark station records reconcile both to independent Parquet footer row counts and to source-reading totals retained in the canonical hourly table.
- 129,925,403 canonical observed raw-station/UTC-hour keys; zero cross-file overlapping hour keys.
- 340,909,461 observed trip source rows: NYC 333,888,858; JC 7,020,603. Counts do not assert exhaustive row-level uniqueness.
- Prior-history coverage fractions are within [0,1]. No missing outcome is made a negative.
- All 20 aggregate JSON fingerprints rechecked. The prepared station manifest contains SHA-256 hashes for 76 hourly/coverage Parquet parts.
- Both notebooks executed from fresh kernels with the project virtual environment: seven trip code cells and nine station code cells, with no error outputs. Six standalone PNG figures exported; the trip-year and station-outcome plots were inspected visually.

## Focused boundary tests

`PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v`

Result: nine tests passed. Tests cover nested/repeated/conflicting ZIP members, alternative month packaging and cache migration, null outcome/operating flags, repeated DST hours, DST-aware 14-day windows, legacy timestamps/string station IDs, annual-hour overlap merging and explicit UTC report serialization. See tests/test_spark_eda.py.

## Code checks

- `.venv/bin/ruff check --config .dskit/quality/ruff.toml src tests notebooks`: passed.
- `.venv/bin/ruff format --check --config .dskit/quality/ruff.toml src tests notebooks`: 13 files already formatted.
- `git diff --check`: passed.

## Limits

This is source-wide EDA, not a finalized NYC training dataset. Identity, geography, operational/capacity rules, exact legacy duplicates, source reuse terms and evaluation periods remain open. The 2026 annual station source ends September 27. Cadence changes affect comparability. No trained-model performance or full feature-pipeline leakage audit is claimed.
