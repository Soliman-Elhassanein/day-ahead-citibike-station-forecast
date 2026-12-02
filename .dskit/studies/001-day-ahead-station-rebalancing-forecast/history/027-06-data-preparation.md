<!-- History entry: 027; IBM step: 06; Created: 2026-12-02T21:22:05+00:00; Reason: Materialize the audited Open Bus station-hour observations -->

# 06 — Data Preparation: Observed Open Bus station-hours

EXP-007 produced 14,911,351 unique rows keyed by source station ID and New York wall-clock hour, partitioned by source month in Snappy Parquet. Of these, 5,043,501 precede September 2016. No unobserved hours were generated. A station hour has a true empty/full flag when at least one valid reading reaches zero for that quantity, false when a valid reading exists but none reaches zero, and null without a valid reading. Keep the in-service reading count, source-reported dock range, representative name and coordinates plus a metadata-variant count. The published dock range preserves source reports and is not a validated installed capacity.

The source timestamp does not carry a UTC offset. Keep 1,839 rows without a unique UTC conversion as local-time-only, including the repeated fall hour. The saved Parquet reconciles all 33,027,795 readings and every station-hour key with Spark and DuckDB checks. There are 2,365,572 empty and 997,253 full observations at the hour grain. This artifact contains observed station measurements and no joined trip features or training split.

Reproduce with `PYTHONPATH=src .venv/bin/python -m citibike_spark.open_bus`. Output is `data/processed/open_bus_station_hourly`. Monthly counts and overlap comparisons are tracked in `reports/spark_eda/open_bus_station_hourly.json`.
