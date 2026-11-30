<!-- History entry: 006; IBM step: 04; Created: 2026-11-30T05:12:03+00:00; Reason: Owner asked for step 4; stages 1 to 3 still have open items. -->

# 04 — Data Collection: Day-ahead station rebalancing forecast

Status: Draft. Items marked `[TODO]` are not decided or not checked. All figures
are *observed* unless marked otherwise.

## Collection Inventory

| Source | Owner | Collection method | Time coverage | Snapshot/version | Permission |
|---|---|---|---|---|---|
| Citi Bike trip files, 8 yearly zips, 4.77 GB | Citi Bike | `download_citibike.py` from the public bucket `s3.amazonaws.com/tripdata`, 2026-11-29 | 2013-06-01 to 2020-12-31 | ART-006 to ART-013 | Public download without an account; [TODO: licence review] |
| Station status, 5 yearly Parquet files, 3.24 GB | Ethan Rosenthal (third-party collection) | `download_station_status.py` from Kaggle `rosenthal/citi-bike-stations`, 2026-11-29 | 2016-09-18 to 2020-12-31 | ART-001 to ART-005 | Public download without an account; CC BY 4.0 (*from domain documentation*), attribution required |

## Lineage and Sampling

- Original generation process: Trip files are Citi Bike's published ride records. Station status comes from polling Citi Bike's public feed about every 2 minutes; the publisher rebuilt the history from the original files in 2026, with hour-level poll times before August 2019. (*from domain documentation*)
- Selection or sampling process: All New York yearly trip files for 2013 to 2020 and all status files for 2016 to 2020, chosen to match the trips on device. No row sampling. Trips from 2021 onwards and Jersey City (`JC-`) files are not part of the project data.
- Derived data: `notebooks/citibike.ipynb` converts the trip zips to `data/processed/trips_<year>.parquet` with a per-year cleaning report. It reads one copy of each month where the 2013 and 2018 zips hold two. This is preparation work, to be recorded in stage 06.
- Join and identity rules:
  - 2016 to 2019: trip station ID to status `legacy_id`; 99.96% to 99.98% of start trips match, by year.
  - 2020: trip IDs use a different format; 99.05% of start trips match by station name. [TODO: 2020 matching rule]
  - Status times are UTC; trip times are New York local time. A check for October 2019 showed correlation 0.619 between hourly inventory change and net trip flow at zero shift, and near zero at shifts of 4 and 5 hours.
- Refresh cadence: None; fixed historical snapshots.
- Snapshot fingerprint or immutable identifier: SHA-256 for all 13 raw files in `artifacts/manifest.md`. Derived trip files and the notebook are not fingerprinted.

## Collection Checks

- Records and distinct entities collected:

| Year | Raw trip rows | Trips after notebook cleaning | Start stations | Status rows | Status station IDs |
|---|---|---|---|---|---|
| 2013 | 5,614,888 | 5,614,254 | 338 | none | none |
| 2014 | 8,081,216 | 8,080,663 | 332 | none | none |
| 2015 | 9,937,969 | 9,935,377 | 488 | none | none |
| 2016 | 13,845,655 | 13,842,078 | 650 | 49,750,413 | 676 |
| 2017 | 16,364,657 | 16,360,488 | 811 | 138,254,931 | 869 |
| 2018 | 17,548,339 | 17,543,815 | 818 | 204,527,987 | 882 |
| 2019 | 20,551,697 | 20,545,579 | 936 | 223,257,093 | 1,010 |
| 2020 | 19,562,314 | 19,547,008 | 1,223 | 275,712,521 | 2,274 |

  Trip rows are counted by source file; the 2020 file includes trips that started in late 2019. Status station IDs are distinct recorded IDs and have not been checked for one station appearing under more than one ID.
- File integrity: Trip zip sizes matched the bucket listing and all 8 passed `unzip -t`. Status file sizes matched the Kaggle listing and had valid Parquet start and end markers.
- Coverage against requirements:

| Requirement (stage 03) | Coverage |
|---|---|
| Bikes available and free docks | From 2016-09-18; no missing bike counts found (rounded to 0.001%); free-dock completeness [TODO: not checked] |
| Hours with at least one status reading, system-wide | Missing: 2016 3 hours (from 19 September), 2017 2,421 (27.6%), 2018 407 (4.65%), 2019 1, 2020 5. Per-station coverage [TODO: not checked] |
| Trips | All months from June 2013 to December 2020; 320 hours with no trip system-wide, longest 100 hours from 2016-01-23. Cause not verified |
| Destination station | Missing for 0.32% of 2013 trips and 0.23% of 2020 trips; 0.01% or less in other years |
| Station capacity | Absent before August 2019; missing in 56.9% of 2019 rows and 0.3% of 2020 rows |
| 14-day input window | With status history starting 2016-09-18, the first full window ends in early October 2016 (*inferred*) |
| Calendar | Derivable from dates; no holiday source collected |

- Collection failures or exclusions: The first trip download was limited to 2013 to 2020 at the owner's request; its four partial files were resumed and completed. No file is known to be missing from the selected years. Large status gaps are June to mid-September 2017 and 7 to 23 January 2018. Depot and test station names occur in the trips.
- Consent, access, and purpose checks: Both sources were downloaded without an account. Use is limited to coursework (*from stakeholder*). Trips from 2013 to 2019 contain birth year and gender, which are not to be used. [TODO: Citi Bike licence terms]

## Sufficiency Decision

- Requirements met: Both outcome fields and trip inputs are on device for overlapping years. Whether they meet quality requirements cannot be judged: [TODO: minimum coverage and accuracy are not decided].
- Known gaps: No status before 2016-09-18; status gaps in 2017 and 2018; no capacity before August 2019; per-station coverage unchecked; 2020 matching rule open.
- Additional collection needed: [TODO: depends on data periods, capacity handling and holiday use]
- Decision to continue, revise, or stop: [TODO: owner decision]. Data understanding can proceed on the collected files (*inferred*).
