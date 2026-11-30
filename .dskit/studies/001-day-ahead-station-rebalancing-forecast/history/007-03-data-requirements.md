<!-- History entry: 007; IBM step: 03; Created: 2026-11-30T10:10:44+00:00; Reason: Revise data requirements to document exact source APIs, time and geographic coverage, post-2020 status gaps, and distinguish NYC scope from supplementary Jersey City files. -->

# 03 — Data Requirements: Day-ahead station rebalancing forecast

Status: Draft. Requirements are based on the owner-approved forecast setup.
Station inclusion, minimum completeness, final study periods, and use of
Jersey City data remain open.

## Required Data Concepts

| Concept | Fields or definition | Granularity | Time requirement | Role and quality need |
|---|---|---|---|---|
| Station inventory | `num_bikes_available`, `num_docks_available`, status timestamp, station ID | One record per station per feed poll | Previous 14 days for inputs; next 24 hours for labels | Required. A shortage label is true if any reading in an hour has zero bikes; overflow is true if any reading has zero free docks. An hour with no reading is unknown. |
| Trips | Start/end timestamps and station IDs or names; coordinates where available | One record per trip | Previous 14 days before midnight | Required as an approved input. Use only trip information available at the forecast cutoff; do not use a later trip end or destination as if already known. Exclude rider details. |
| Station identity and metadata | Station ID, name, location, capacity, station status | Station, as recorded at each historical period | Must match the date being modeled | Needed to identify NYC stations and join trips to status. Current metadata cannot be treated as historical metadata. |
| Capacity | Historical station capacity, where recorded | Station over time | Known at the forecast cutoff | Approved input, but absent from the status archive before August 2019 and partly missing later. [TODO: decide how to handle missing historical capacity.] |
| Calendar | Local date, hour, weekday/weekend, and other approved date features | Forecast hour | Known at midnight | Derivable from timestamps in `America/New_York`; no separate holiday source has been selected. |

## Population, Outcome, and Timing

- Target population: Citi Bike stations in New York City, as approved in the
  business understanding. [TODO: decide depot/test exclusions and minimum
  station inclusion rule.]
- Jersey City: `JC-` trip archives are a separate geography. The five
  user-requested Jersey City archives are supplementary collection only; they
  must not be mixed into the approved NYC population unless the owner changes
  the project scope. A matching Jersey City station-status history has not been
  established.
- Unit of observation: Station by forecast day by hour, for the 24 hours after
  midnight New York time.
- Outcomes: Shortage if any observed status reading within the hour reports
  zero available bikes; overflow if any reading reports zero available docks.
  These are observable empty/full states, not estimates of unmet demand.
- Inputs: The 14 days before the forecast time, using the approved inventory,
  trips, calendar, and capacity concepts. Only information available before
  midnight may be used.
- Label requirement: Status readings must cover the forecast hours. A missing
  hour is unknown and cannot be labeled as problem-free.
- [TODO: decide daylight-saving time handling and final
  training/validation/test periods.]

## Sources, APIs, and Required History

### Citi Bike trip histories

- Operator page: [Citi Bike System Data](https://citibikenyc.com/system-data).
- Public archive index: [S3 tripdata index](https://s3.amazonaws.com/tripdata/index.html).
- Listing API used by `download_citibike.py`: [Amazon S3 ListObjectsV2](https://docs.aws.amazon.com/AmazonS3/latest/API/API_ListObjectsV2.html), called as `https://s3.amazonaws.com/tripdata?list-type=2`. It returns object keys and sizes without an account. The script downloads objects from `https://s3.amazonaws.com/tripdata/{filename}`.
- The listed NYC archives are named `YYYY-citibike-tripdata.zip` or
  `YYYYMM-citibike-tripdata.zip`. The collection list observed on 2026-11-30
  contains 45 NYC archives spanning 2013-06 through 2026-10: 2013–2023 yearly
  files and monthly files from 2024-01 through 2026-10. The bucket listing is
  live and may change.
- Jersey City trip files have the `JC-` prefix and are separately published.
  The downloader currently selects only the five owner-requested files from
  2015-09 through 2016-01, not the later Jersey City months.
- Citi Bike says current trip files contain ride type, timestamps, station IDs,
  names and coordinates; older formats also contained birth year and gender.
  Rider details are prohibited for this study.
- Citi Bike's [Data Sharing Policy](https://citibikenyc.com/data-sharing-policy)
  applies. It allows analysis and non-commercial reports/studies but prohibits
  redistributing the data as a standalone dataset. Source files remain local
  and out of Git.

### Historical station status

- Dataset: [Ethan Rosenthal's Kaggle archive,
  `rosenthal/citi-bike-stations`](https://www.kaggle.com/datasets/rosenthal/citi-bike-stations),
  documented as CC BY 4.0; attribution is required.
- Dataset API used by `download_station_status.py`:
  - File listing: `https://www.kaggle.com/api/v1/datasets/list/rosenthal/citi-bike-stations`
  - File download: `https://www.kaggle.com/api/v1/datasets/download/rosenthal/citi-bike-stations/{filename}`
- On-device archive coverage: 2016-09-18 through 2020-12-31, in five annual
  Parquet files. Polling is about every two minutes in the later data; before
  August 2019 report times have only hourly precision. System-wide gaps are
  especially large in mid-2017 and January 2018. See the stage 04 collection
  record and `DATA_DOWNLOAD_STATUS.md` for file-level status.
- Required outcome fields are `num_bikes_available` and
  `num_docks_available`. Capacity and status metadata are not available in all
  years. Earlier absence of disabled-bike/dock fields is not a zero value.

### Current GBFS station feeds and later status history

- Citi Bike's live feed index is the [GBFS 2.3 discovery
  endpoint](https://gbfs.citibikenyc.com/gbfs/2.3/gbfs.json). It currently
  points to live [station information](https://gbfs.lyft.com/gbfs/2.3/bkn/en/station_information.json)
  and [station status](https://gbfs.lyft.com/gbfs/2.3/bkn/en/station_status.json)
  feeds. The older aliases are `https://gbfs.citibikenyc.com/gbfs/en/station_information.json`
  and `https://gbfs.citibikenyc.com/gbfs/en/station_status.json`.
- These endpoints return current state, not a historical archive. They can
  provide current station metadata or be polled to create a future history;
  they cannot fill past labels by themselves.
- The [NYC Comptroller's 2023 report](https://comptroller.nyc.gov/reports/riding-forward-overhauling-citi-bikes-contract-for-better-more-equitable-service/)
  describes a separate 15-minute GBFS collection for June–July 2023. The
  [Comptroller's GitHub project](https://github.com/NYCComptroller/citi-bike-gbfs)
  provides collection code and says its `sample-data` branch has some March
  2024 data. These are partial periods, not a continuous 2021-onward archive;
  neither has been collected into this study.
- No complete station-status history for 2021 onward was found in the reviewed
  sources. A post-2020 final test period requires additional historical status
  data; post-2020 trip archives alone do not provide the outcome labels.

## Relationships, Formats, and Time

- Trip archives contain zipped CSVs, including multiple CSVs for some high-
  volume months. Station history is Parquet; the live feed is JSON/GBFS.
- Join each trip to the station identity valid at the trip time, then align
  status and trips by station and time. Station IDs changed formats over time;
  documented match rates are high for 2016–2019 and lower/different in 2020.
  [TODO: finalize the 2020 identity rule.]
- Trip times are New York local time; GBFS/status timestamps are UTC. Convert
  them consistently while preserving daylight-saving transitions.
- No independent calendar or holiday API is selected. Calendar features may be
  derived from timestamps; holiday features remain undecided.

## Governance, Quality, and Feasibility

- Purpose: Coursework only; no live operational use. Credit Citi Bike and
  Ethan Rosenthal. Keep raw files out of Git.
- [TODO: set study periods and per-station/hour minimum coverage.] Report
  missing status hours as unknown; do not impute an empty/full outcome without
  an approved rule.
- Do not use rider age, gender, bike ID, or other rider-level details.
- Capacity values absent before August 2019 and missing station intervals need
  an approved handling rule before modeling. [TODO: choose handling rule.]
- Jersey City trips require a separate NJ population definition and matching
  status history before they can support this NYC study's station outcomes.
- The study cannot train or evaluate an empty/full outcome for a period lacking
  timestamped status readings, or where station identity cannot be resolved.
  Post-2020 validation/testing is blocked until suitable status history is
  collected or the owner selects a different period.
