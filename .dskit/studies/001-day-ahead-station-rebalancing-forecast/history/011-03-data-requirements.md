<!-- History entry: 011; IBM step: 03; Created: 2026-11-30T21:02:37+00:00; Reason: The owner asked about remaining NYC and Jersey City data. Live S3 inventory showed 133 JC monthly trip archives, not just the five initially selected. Revise requirements to identify all available NJ archives while keeping the approved analytical population as NYC unless changed. -->

# 03 — Data Requirements: Expanded archive inventory

Status: Draft. This update records available supplementary Jersey City trip
history and a later station-status sample. The approved analytical population
remains NYC; use of Jersey City as a modeling population has not been approved.

## Required Data and Available Coverage

| Data | Required / available coverage | Role and current gap |
|---|---|---|
| Station inventory | Bikes available, free docks, timestamp and station ID; hourly outcomes for the next 24 hours, using history before midnight | Required target labels. Kaggle archive covers 2016-09-18 through 2020-12-31. A separate Comptroller sample covers 2024-03-12 through 2024-03-23 at about 15-minute intervals. Continuous station-status history for 2021–2023 and 2024-03-24 onward is still missing. |
| NYC trips | Operator trip archives and station IDs/times, with forecasts limited to information available before midnight | 45 NYC archives listed on S3 as of 2026-11-30, spanning 2013-06 through 2026-10. These include annual files through 2023 and monthly files after that. Exact files and current local state are in `DATA_DOWNLOAD_STATUS.md`. |
| Jersey City trips | Separate `JC-` archives, kept geographically separate from NYC | 133 JC archives listed on S3 as of 2026-11-30, spanning 2015-09 through 2026-10 with month gaps. All listed files are included in the expanded collection. They do not provide station-status labels and do not change the approved NYC population. |
| Station metadata | Historical station IDs and capacity matched to each data period | Kaggle has capacity only in later years. The 2024 sample contains capacity and station identifiers, but no approved station matching rule exists across ID formats. |
| Calendar | New York local hour, date and weekday, derivable from timestamps | No separate calendar API selected. |

## Sources and Provenance

- NYC and Jersey City trip objects: public Citi Bike S3 listing at
  `https://s3.amazonaws.com/tripdata?list-type=2`; object GET at
  `https://s3.amazonaws.com/tripdata/{filename}`. The official landing page is
  [Citi Bike System Data](https://citibikenyc.com/system-data). Data.gov's
  [Citi Bike catalog entry](https://catalog.data.gov/dataset/citi-bike-system-data)
  describes non-`JC` files as NYC and `JC`-prefixed files as Jersey City.
- Existing historical status: [Ethan Rosenthal's Kaggle archive,
  `rosenthal/citi-bike-stations`](https://www.kaggle.com/datasets/rosenthal/citi-bike-stations),
  documented there as CC BY 4.0.
- Additional status sample: [NYCComptroller/citi-bike-gbfs,
  `sample-data` branch](https://github.com/NYCComptroller/citi-bike-gbfs/tree/sample-data),
  file `dataset.parquet` (10,853,196 bytes). The repository README describes
  polling Citi Bike's GBFS feed and building a station-time dataset. Its root
  has no repository license; terms for reuse remain to be reviewed. The file
  stays local and out of Git.
- The [NYC Comptroller report](https://comptroller.nyc.gov/reports/riding-forward-overhauling-citi-bikes-contract-for-better-more-equitable-service/)
  reports that staff collected 15-minute status readings during June and July
  2023. Its report page does not provide a complete continuing archive.
- Citi Bike's live [GBFS discovery feed](https://gbfs.citibikenyc.com/gbfs/2.3/gbfs.json)
  publishes current station information/status; it is not itself a historical
  archive. The third-party `citibikehistory.com` graphing site describes a
  30-day display, not a multi-year archive.

## Population, Timing, and Limits

- Forecast unit: NYC station by hour, for each of the 24 hours after midnight.
- Shortage: any status reading in the hour has zero available bikes. Overflow:
  any reading has zero available docks. An hour without observations is
  unknown, not a negative outcome.
- Inputs are limited to records available before the forecast cutoff. A trip's
  later end time or destination cannot be used as though known at midnight.
- Jersey City trip archives are supplementary and must not be mixed into the
  approved NYC station population. Matching Jersey City status history has not
  been established.
- The 2024 sample file contains 1,812,548 rows, 2,212 station IDs and 820
  snapshots from 2024-03-12 23:40:49 through 2024-03-23 16:49:01 Africa/Cairo
  time. It is a partial sample and cannot replace the missing years.
- Historical ID matching, station coverage rules, capacity handling, time
  splits and minimum completeness remain open decisions. No post-2020 model
  evaluation is feasible without suitable station-status labels.
