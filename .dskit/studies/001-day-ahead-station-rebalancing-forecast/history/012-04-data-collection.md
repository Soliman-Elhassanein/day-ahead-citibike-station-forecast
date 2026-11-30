<!-- History entry: 012; IBM step: 04; Created: 2026-11-30T21:02:37+00:00; Reason: Collect the remaining NYC trip files, expand the downloader to the full public JC archive listing, and acquire the available public March 2024 station-status sample. -->

# 04 — Data Collection: Expanded NYC, Jersey City, and station status

Status: Draft. All trip files currently listed by Citi Bike's public S3 bucket
are downloaded and size-checked. Station status remains incomplete after 2020,
and permission terms for the supplemental GitHub sample need review.

## Collection Inventory

| Source | Owner | Collection method | Coverage | Collected state | Permission / handling |
|---|---|---|---|---|---|
| NYC trip archives | Lyft / Citi Bike | `download_citibike.py`; S3 ListObjectsV2 and public object GET | 45 listed archives, 2013-06 through 2026-10; yearly through 2023, monthly afterward | 45/45 complete; byte sizes match S3 | [Citi Bike Data Sharing Policy](https://citibikenyc.com/data-sharing-policy) permits non-commercial analysis/reporting and prohibits standalone redistribution; raw files stay local and out of Git |
| Jersey City (`JC-`) trip archives | Lyft / Citi Bike | Same S3 listing and object GET | 133 listed monthly archives, 2015-09 through 2026-10, with some absent months | 133/133 complete; byte sizes match S3 | Kept distinct from the approved NYC study population; same source terms and local-only handling |
| Historical station status, 2016–2020 | Ethan Rosenthal | Kaggle dataset API through `download_station_status.py` | Five annual Parquet files, 2016-09-18 through 2020-12-31 | All five present; SHA-256 values ART-001 through ART-005 | Kaggle dataset documents CC BY 4.0; attribute collector and dataset |
| Supplemental station status, March 2024 | NYC Comptroller project `NYCComptroller/citi-bike-gbfs` | Downloaded `dataset.parquet` from the `sample-data` branch | 2024-03-12 23:40:49 through 2024-03-23 16:49:01 Africa/Cairo; 820 snapshots, 2,212 station IDs, 1,812,548 rows | Present locally at `data/external/citi_bike_gbfs_sample_202403.parquet` (10,853,196 bytes; ART-015) | Repository root declares no license. Kept out of Git; review reuse terms before incorporating into analysis |
| Live GBFS station feed | Citi Bike / Lyft | GBFS 2.3 discovery and live status endpoints | Current station state | Not collected as a past archive | Live feed cannot fill earlier labels without repeated polling |

The trip inventory contains **178 files and 33.08 GB compressed** at snapshot
time: 45 NYC and 133 JC archives. See [`DATA_DOWNLOAD_STATUS.md`](../../../../DATA_DOWNLOAD_STATUS.md)
for all filenames, expected/local byte counts, station-status files, and the
snapshot timestamp.

## Lineage and Checks

- The public S3 listing was queried across all continuation pages. NYC files
  were selected by the documented annual/monthly naming pattern; all listed
  `JC-` trip archives were included after the owner asked about the remaining
  Jersey City data. Data.gov describes non-`JC` files as NYC and `JC`-prefixed
  files as Jersey City.
- All 178 trip archives have local byte sizes matching the live S3 object
  listing. There are no partial files or size mismatches. The script validates
  object size before moving each `.part` file to its completed filename.
- One source key is spelled `JC-201708 citibike-tripdata.csv.zip` with a space.
  The downloader now URL-encodes object keys; that file downloaded and passed
  the same size check.
- The March 2024 Parquet's SHA-256 is
  `661221e1f6fc01ba6475cee61597e432fc0858689195b6c12255a6c005b52fc4`. Its
  row count, distinct station count, snapshot count, and first/last times were
  read from the downloaded Parquet using DuckDB.
- The expanded ZIP collection has not all received independent `unzip -t`
  checks or SHA-256 fingerprints. The original eight trip archives and five
  Kaggle Parquet files retain their prior fingerprints in the artifact
  manifest.
- All raw trip and station files remain under ignored `data/`; no raw data was
  added to Git. No Citi Bike downloader process is active.

## Coverage and Sufficiency

- Trip history is now locally complete for every NYC and JC trip archive
  listed by S3 at the snapshot time. The list is live and can change as new
  months are published.
- Jersey City records remain separate from NYC and are supplementary only.
  Jersey City station-status history has not been established, so those trips
  cannot supply the approved NYC station outcome labels.
- The Kaggle status archive ends in 2020. The Comptroller project's March 2024
  sample adds about 11 days, but leaves 2021–2023 and nearly all dates after
  2024-03-23 without local historical status. The Comptroller report describes
  a separate June–July 2023 capture; no raw data file from that capture was
  collected in this task. The current GBFS feed is not a past archive.
- Trip collection is complete for the current S3 listing. The overall data
  requirements are not yet sufficient for continuous post-2020 outcome
  evaluation. Study periods, minimum station coverage, capacity handling,
  identity matching, and reuse terms for the March 2024 sample remain open.

## Downloader Change

`download_citibike.py` now selects all listed `JC-` trip archive keys in
addition to the NYC archives. Its `--only FILENAME ...` option still allows a
bounded run. Ruff check and format check passed after the change.
