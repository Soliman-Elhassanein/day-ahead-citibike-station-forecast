<!-- History entry: 016; IBM step: 04; Created: 2026-12-01T09:08:21+00:00; Reason: Record verified Kaggle 2021–2026 footer metadata, Max Halford monthly downloads, and raw GitHub snapshot inventories; distinguish source availability from local downloads. -->

# 04 — Data Collection: Broad source search and corrected Kaggle coverage

Status: Source availability verified. Later annual files are not fully downloaded. This entry supersedes prior claims that the Kaggle source ends in 2020.

## Main correction

The public API at https://www.kaggle.com/api/v1/datasets/list/rosenthal/citi-bike-stations lists annual files for every year 2016–2026. Previous work inferred source coverage from the five local files selected by the downloader's 2016–2020 defaults. That inference was wrong.

HTTP range GET requests to `https://www.kaggle.com/api/v1/datasets/download/rosenthal/citi-bike-stations/{filename}` returned 206 responses, matching object sizes and valid PAR1 trailers. Footer bytes were read using PyArrow. No credentials were needed. Signed redirect URLs are excluded from committed evidence. Below are fetched_at extrema from all row-group statistics (UTC), not a full scan of all rows.

| File | Bytes | Footer row count | First fetched_at UTC | Last fetched_at UTC |
|---|---:|---:|---|---|
| citi_bike_stations_2021.parquet | 1765598073 | 394010533 | 2021-01-01 00:00:23+00:00 | 2021-12-31 23:58:23+00:00 |
| citi_bike_stations_2022.parquet | 2153579269 | 443907481 | 2022-01-01 00:00:22+00:00 | 2022-12-31 23:58:22+00:00 |
| citi_bike_stations_2023.parquet | 2656215530 | 524126091 | 2023-01-01 00:00:22+00:00 | 2023-12-31 23:58:22+00:00 |
| citi_bike_stations_2024.parquet | 4234418129 | 584142733 | 2024-01-01 00:00:22+00:00 | 2024-12-31 23:58:22+00:00 |
| citi_bike_stations_2025.parquet | 4346690749 | 593469003 | 2025-01-01 00:00:22+00:00 | 2025-12-31 23:58:22+00:00 |
| citi_bike_stations_2026.parquet | 3160953248 | 469086327 | 2026-01-01 00:00:22+00:00 | 2026-09-27 23:58:30.172000+00:00 |

These six files total **18,317,454,998 bytes (18.32 GB)**. All six contain station IDs, bike/dock counts, capacity, operability, collection timestamps, legacy_id and current_station_id. Timestamp extrema span each calendar year 2021–2025; 2026 ends September 27. Extrema do not establish gap-free collection or station-level completeness. Full-file integrity, field semantics, identity, geography and coverage still need checks after collection.

## Max Halford: independent downloadable monthly archive

Source: https://github.com/MaxHalford/bike-sharing-history ; coverage: https://raw.githubusercontent.com/MaxHalford/bike-sharing-history/main/ARCHIVES.md . Public bucket listing: `https://storage.googleapis.com/storage/v1/b/bike-sharing-history/o?prefix=new-york-city/citibike/&maxResults=1000`.

The listing contains 28 Parquet objects, 461,030,850 bytes, covering April and August–December 2024, all months of 2025, and January–October 2026. No NYC objects were listed for 2021–2023 or May–July 2024. Direct GET pattern: `https://storage.googleapis.com/bike-sharing-history/new-york-city/citibike/{year}/{Mon}.parquet`.

Three full samples were downloaded and read with DuckDB in UTC:

| Month | Rows | Stations | First committed_at_utc | Last committed_at_utc |
|---|---:|---:|---|---|
| 2024-Apr | 348608 | 2207 | 2024-04-10T21:45:34Z | 2024-04-12T14:48:40Z |
| 2025-Jan | 6151801 | 2237 | 2025-01-01T00:27:34Z | 2025-01-31T23:49:15Z |
| 2026-Oct | 9294593 | 2524 | 2026-10-01T00:02:14Z | 2026-10-31T23:49:25Z |

All sampled rows have non-null num_bikes_available and num_docks_available. April 2024 is only a short partial month. Fields include IDs, coordinates, capacity and operability. committed_at_utc is a Git commit timestamp, not an independently verified GBFS last_reported timestamp. Collection is described as approximately 12-minute best effort; data density and gaps require auditing. Only three samples, not the full 28-file set, are saved locally. Object generations and publisher MD5 values are retained in the report.

## GitHub raw snapshots

Recursive trees/subtrees were inventoried. Earliest/latest JSON bodies were read for all sources below except archive-citibike-gbfs-1 (inventory only). Observed endpoint last_updated values matched filenames. Counts are snapshot files, not station rows. Overlapping archives must not be treated as independent observations.

| Repository | Status files | First filename timestamp UTC | Last filename timestamp UTC |
|---|---:|---|---|
| [dlevine01/archive-citibike-gbfs](https://github.com/dlevine01/archive-citibike-gbfs) | 7929 | 2023-06-08T14:58:03+00:00 | 2023-09-10T22:54:05+00:00 |
| [dlevine01/archive-citibike-gbfs-1](https://github.com/dlevine01/archive-citibike-gbfs-1) | 8689 | 2023-05-26T02:26:55+00:00 | 2023-09-07T18:28:52+00:00 |
| [cj-robinson/citi-bike-gbfs](https://github.com/cj-robinson/citi-bike-gbfs) | 13122 | 2024-10-16T03:08:57+00:00 | 2025-02-26T09:53:01+00:00 |
| [juliariec/citibike-data](https://github.com/juliariec/citibike-data) | 10116 | 2024-03-23T17:36:43+00:00 | 2024-08-02T13:01:46+00:00 |
| [jkyeaton/recording-citi-bike-gbfs](https://github.com/jkyeaton/recording-citi-bike-gbfs) | 7972 | 2025-06-26T19:25:42+00:00 | 2026-11-30T22:29:24+00:00 |

The dlevine archives contain the formerly unlocated 2023 raw-capture lead, including June–July; identity with the exact Comptroller report input is not established. Juliariec supplies March–August 2024. C.J. Robinson's current tree supplies October 2024–February 2025 (do not infer all historical article dates remain in this tree). J.K. Yeaton's latest sampled JSON contains 2,519 stations and is dated November 30, 2026; capture becomes sparse, with only 99 status files listed for November. GitHub raw collections were inspected, not bulk-downloaded.

## Broad search and exclusions

Web/GitHub searches included station status, historical availability, GBFS, archive, snapshots, Kaggle, Hugging Face, Zenodo and Dataverse terms, plus Reddit project posts and their linked sites. This is not proof that no other sources exist.

- Reddit live-map post links mattbolanos/pedal-map; no bulk download was verified.
- morebikes.nyc moved to bike-stats.city; no downloadable multi-year snapshot archive was verified.
- ctbk.dev's previously identified coverage API returned 403 during this check; not counted as newly verified coverage.
- The 2017–2024 station-behavior paper uses trip-derived panels and a single January 2026 station JSON snapshot, not continuous historical inventory.
- Rosenthal's own 2022 talk already mentioned data through Dec 2021: https://www.ethanrosenthal.com/talks/nyc-open-data-2022/ . This prompted the live Kaggle recheck.

## Provenance, limits and next action

Detailed source inventories, row counts, schemas, footer hashes, GCS object generations and Git tree identifiers are in `artifacts/station-source-search-20261201.json`. Listings, footer bytes and three complete monthly samples are saved under ignored `data/external/station_source_checks_20261201/`. No signed URLs or raw station records are committed.

Kaggle's previously documented CC BY 4.0 attribution applies; retain collector/source credit. Alternate collectors' data terms remain to be checked separately from code licenses and Citi Bike source terms. No model or prepared outcome labels were created.

The existing command `.venv/bin/python download_station_status.py --from 2021 --to 2026` selects the six missing annual files. No code change is necessary, and no full annual-file transfer was started in this investigation.

Sufficiency: substantial station-history files exist for every formerly missing year through September 2026, with a confirmed downloadable October supplement. The next step is collection and quality validation. Do not claim uninterrupted station coverage, NYC-only geography or model readiness from footer extrema alone.
