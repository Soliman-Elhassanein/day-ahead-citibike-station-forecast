# Data download inventory

**Snapshot:** 2026-11-30T11:49:35+02:00 (Africa/Cairo). This is a point-in-time record; the Citi Bike transfer is still running, so update it after the transfer finishes.

## Citi Bike trip archives

Source: [Citi Bike public S3 trip-data archive](https://s3.amazonaws.com/tripdata/index.html). Target set is the 45 NYC archives found by the downloader plus the five Jersey City archives explicitly selected for this project. The listing API reported **32.86 GB** total at snapshot time.

| Status | Files |
|---|---:|
| Complete (local file size matches source listing) | 24 |
| Partial (`.part` file) | 4 |
| Missing (not yet downloaded) | 22 |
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
| `202407-citibike-tripdata.zip` | 923324464 | 908074450 | Partial |
| `202408-citibike-tripdata.zip` | 900042686 | 900042686 | Complete |
| `202409-citibike-tripdata.zip` | 976527118 | 976527118 | Complete |
| `202410-citibike-tripdata.zip` | 1006602893 | 957332402 | Partial |
| `202411-citibike-tripdata.zip` | 724347545 | 181566500 | Partial |
| `202412-citibike-tripdata.zip` | 450806412 | 115429205 | Partial |
| `202501-citibike-tripdata.zip` | 414213312 | 0 | Missing |
| `202502-citibike-tripdata.zip` | 396008433 | 0 | Missing |
| `202503-citibike-tripdata.zip` | 618260276 | 0 | Missing |
| `202504-citibike-tripdata.zip` | 727249076 | 0 | Missing |
| `202505-citibike-tripdata.zip` | 844446636 | 0 | Missing |
| `202506-citibike-tripdata.zip` | 929043436 | 0 | Missing |
| `202507-citibike-tripdata.zip` | 973875638 | 0 | Missing |
| `202508-citibike-tripdata.zip` | 1000258641 | 0 | Missing |
| `202509-citibike-tripdata.zip` | 1032411368 | 0 | Missing |
| `202510-citibike-tripdata.zip` | 924115389 | 0 | Missing |
| `202511-citibike-tripdata.zip` | 667113932 | 0 | Missing |
| `202512-citibike-tripdata.zip` | 407790791 | 0 | Missing |
| `202601-citibike-tripdata.zip` | 353829139 | 0 | Missing |
| `202602-citibike-tripdata.zip` | 237639864 | 0 | Missing |
| `202603-citibike-tripdata.zip` | 574841304 | 0 | Missing |
| `202604-citibike-tripdata.zip` | 164592563 | 0 | Missing |
| `202605-citibike-tripdata.zip` | 916981226 | 0 | Missing |
| `202606-citibike-tripdata.zip` | 1051241498 | 0 | Missing |
| `202607-citibike-tripdata.zip` | 974302094 | 0 | Missing |
| `202608-citibike-tripdata.zip` | 1024034405 | 0 | Missing |
| `202609-citibike-tripdata.zip` | 972151835 | 0 | Missing |
| `202610-citibike-tripdata.zip` | 314905579 | 0 | Missing |
| `JC-201509-citibike-tripdata.csv.zip` | 127657 | 127657 | Complete |
| `JC-201510-citibike-tripdata.csv.zip` | 366062 | 366062 | Complete |
| `JC-201511-citibike-tripdata.csv.zip` | 288054 | 288054 | Complete |
| `JC-201512-citibike-tripdata.csv.zip` | 227741 | 227741 | Complete |
| `JC-201601-citibike-tripdata.csv.zip` | 144314 | 144314 | Complete |

## Historical station-status data

Source: [Kaggle `rosenthal/citi-bike-stations`](https://www.kaggle.com/datasets/rosenthal/citi-bike-stations), collected by Ethan Rosenthal and documented as CC BY 4.0 in the project artifact manifest. All five expected files are present locally; SHA-256 fingerprints are in `.dskit/studies/001-day-ahead-station-rebalancing-forecast/artifacts/manifest.md`.

| File | Local bytes | Status |
|---|---:|---|
| `citi_bike_stations_2016.parquet` | 145211571 | Present |
| `citi_bike_stations_2017.parquet` | 419879831 | Present |
| `citi_bike_stations_2018.parquet` | 676240148 | Present |
| `citi_bike_stations_2019.parquet` | 746390275 | Present |
| `citi_bike_stations_2020.parquet` | 1250342395 | Present |

| Expected station-status file | Status |
|---|---|
| `citi_bike_stations_2016.parquet` | Present |
| `citi_bike_stations_2017.parquet` | Present |
| `citi_bike_stations_2018.parquet` | Present |
| `citi_bike_stations_2019.parquet` | Present |
| `citi_bike_stations_2020.parquet` | Present |

## Resume the trip downloads

From the project root, run `python3 -I download_citibike.py`. It skips completed archives and resumes partial `.part` files. Raw archives are in `data/raw/` and are excluded from Git.
