<!-- History entry: 029; IBM step: 06; Created: 2026-12-03T09:27:11+00:00; Reason: Remove the date and UTC timestamps from the training export -->

# 06 — Data Preparation: Training export version 004

Version 004 selects the prepared Parquet columns from version 003 except for `forecast_date_ny`, `forecast_at_utc`, and `target_hour_utc`. The training export uses the split saved on each source row. Version 003 carries the station-hour keys needed for date joins and split audits.

Both holiday distances include the current day. A holiday has zero in both. The export carries the same holiday values as version 003.
