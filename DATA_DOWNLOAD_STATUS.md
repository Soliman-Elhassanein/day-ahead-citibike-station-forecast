# Data download inventory

**Snapshot:** 2026-11-30T14:01:48+02:00 (Africa/Cairo). No download process was active. The owner requested that the four already-active archives finish and that no other archives start.

## Citi Bike trip archives

Source: [Citi Bike System Data](https://citibikenyc.com/system-data), public [S3 tripdata bucket](https://s3.amazonaws.com/tripdata/index.html), listed using `https://s3.amazonaws.com/tripdata?list-type=2`. Target scope remains 45 NYC archives and the five Jersey City archives explicitly requested. NYC archives span 2013-06 through 2026-10; target total is 32.86 GB compressed.

| Status | Files |
|---|---:|
| Complete (local size matches S3 listing) | 39 |
| Partial (`.part`) | 0 |
| Not downloaded | 11 |
| Size mismatch | 0 |

| File | Expected bytes | Local bytes | Status |
|---|---:|---:|---|
| `2013-citibike-tripdata.zip` | 329797836 | 329797836 | Complete |
| `2014-citibike-tripdata.zip` | 224608955 | 224608955 | Complete |
| `2015-citibike-tripdata.zip` | 276450868 | 276450868 | Complete |
| `2016-citibike-tripdata.zip` | 435167562 | 435167562 | Complete |
| `2017-citibike-tripdata.zip` | 557126574 | 557126574 | Complete |
| `2018-citibike-tripdata.zip` | 1337685504 | 1337685504 | Complete |
| `2019-citibike-tripdata.zip` | 858704099 | 858704099 | Complete |
| `2020-citibike-tripdata.zip` | 751199232 | 751199232 | Complete |
| `2021-citibike-tripdata.zip` | 1074415437 | 1074415437 | Complete |
| `2022-citibike-tripdata.zip` | 1231367136 | 1231367136 | Complete |
| `2023-citibike-tripdata.zip` | 1602415356 | 1602415356 | Complete |
| `202401-citibike-tripdata.zip` | 369035302 | 369035302 | Complete |
| `202402-citibike-tripdata.zip` | 414712349 | 414712349 | Complete |
| `202403-citibike-tripdata.zip` | 520746126 | 520746126 | Complete |
| `202404-citibike-tripdata.zip` | 629567797 | 629567797 | Complete |
| `202405-citibike-tripdata.zip` | 809097529 | 809097529 | Complete |
| `202406-citibike-tripdata.zip` | 936046329 | 936046329 | Complete |
| `202407-citibike-tripdata.zip` | 923324464 | 923324464 | Complete |
| `202408-citibike-tripdata.zip` | 900042686 | 900042686 | Complete |
| `202409-citibike-tripdata.zip` | 976527118 | 976527118 | Complete |
| `202410-citibike-tripdata.zip` | 1006602893 | 1006602893 | Complete |
| `202411-citibike-tripdata.zip` | 724347545 | 724347545 | Complete |
| `202412-citibike-tripdata.zip` | 450806412 | 450806412 | Complete |
| `202501-citibike-tripdata.zip` | 414213312 | 414213312 | Complete |
| `202502-citibike-tripdata.zip` | 396008433 | 396008433 | Complete |
| `202503-citibike-tripdata.zip` | 618260276 | 618260276 | Complete |
| `202504-citibike-tripdata.zip` | 727249076 | 727249076 | Complete |
| `202505-citibike-tripdata.zip` | 844446636 | 844446636 | Complete |
| `202506-citibike-tripdata.zip` | 929043436 | 929043436 | Complete |
| `202507-citibike-tripdata.zip` | 973875638 | 973875638 | Complete |
| `202508-citibike-tripdata.zip` | 1000258641 | 1000258641 | Complete |
| `202509-citibike-tripdata.zip` | 1032411368 | 1032411368 | Complete |
| `202510-citibike-tripdata.zip` | 924115389 | 924115389 | Complete |
| `202511-citibike-tripdata.zip` | 667113932 | 667113932 | Complete |
| `202512-citibike-tripdata.zip` | 407790791 | 0 | Not downloaded |
| `202601-citibike-tripdata.zip` | 353829139 | 0 | Not downloaded |
| `202602-citibike-tripdata.zip` | 237639864 | 0 | Not downloaded |
| `202603-citibike-tripdata.zip` | 574841304 | 0 | Not downloaded |
| `202604-citibike-tripdata.zip` | 164592563 | 0 | Not downloaded |
| `202605-citibike-tripdata.zip` | 916981226 | 0 | Not downloaded |
| `202606-citibike-tripdata.zip` | 1051241498 | 0 | Not downloaded |
| `202607-citibike-tripdata.zip` | 974302094 | 0 | Not downloaded |
| `202608-citibike-tripdata.zip` | 1024034405 | 0 | Not downloaded |
| `202609-citibike-tripdata.zip` | 972151835 | 0 | Not downloaded |
| `202610-citibike-tripdata.zip` | 314905579 | 0 | Not downloaded |
| `JC-201509-citibike-tripdata.csv.zip` | 127657 | 127657 | Complete |
| `JC-201510-citibike-tripdata.csv.zip` | 366062 | 366062 | Complete |
| `JC-201511-citibike-tripdata.csv.zip` | 288054 | 288054 | Complete |
| `JC-201512-citibike-tripdata.csv.zip` | 227741 | 227741 | Complete |
| `JC-201601-citibike-tripdata.csv.zip` | 144314 | 144314 | Complete |

## Historical station-status data

Source: [Kaggle `rosenthal/citi-bike-stations`](https://www.kaggle.com/datasets/rosenthal/citi-bike-stations), collected by Ethan Rosenthal and documented as CC BY 4.0. All five Parquet files are present; SHA-256 values are recorded in `.dskit/studies/001-day-ahead-station-rebalancing-forecast/artifacts/manifest.md`.

| File | Local bytes | Status |
|---|---:|---|
| `citi_bike_stations_2016.parquet` | 145211571 | Present |
| `citi_bike_stations_2017.parquet` | 419879831 | Present |
| `citi_bike_stations_2018.parquet` | 676240148 | Present |
| `citi_bike_stations_2019.parquet` | 746390275 | Present |
| `citi_bike_stations_2020.parquet` | 1250342395 | Present |

## Stop/resume behavior

The four archives that were active when the owner requested the stop—`202508-citibike-tripdata.zip`, `202509-citibike-tripdata.zip`, `202510-citibike-tripdata.zip`, and `202511-citibike-tripdata.zip`—finished. No other archive was started afterward. The downloader supports `--only FILENAME ...` for a bounded selection; its default invocation still targets the full list, so do not rerun it unless more files are requested.

Raw files remain under `data/raw/` and are excluded from Git. A complete byte-size match is the downloader validation; the post-2020 archives have not all received SHA-256 fingerprints or independent `unzip -t` checks.
