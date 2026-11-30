# Artifact and Provenance Manifest — Day-ahead station rebalancing forecast

Register datasets, prepared snapshots, figures, tables, reports, and analytical
outputs with `dskit artifact PATH --kind KIND --source SOURCE --fingerprint VALUE`.
Do not place secrets or private/raw data in this manifest.

| ID | Kind | Path or URI | Fingerprint | Source | Created | Notes |
|---|---|---|---|---|---|---|
| ART-001 | raw-station-status | data/raw/station_status/citi_bike_stations_2016.parquet | sha256:274b1eca8a630b4617865a7ebf1293a391776fc0d3ba58ad4838132bc393e142 | kaggle.com/datasets/rosenthal/citi-bike-stations (CC BY 4.0, Ethan Rosenthal), downloaded 2026-11-29 | 2026-11-29T20:10:23+00:00 | — |
| ART-002 | raw-station-status | data/raw/station_status/citi_bike_stations_2017.parquet | sha256:16aaf7735eb24982bac28177af812c7885beb420f4477da6d5409bf0441259e1 | kaggle.com/datasets/rosenthal/citi-bike-stations (CC BY 4.0, Ethan Rosenthal), downloaded 2026-11-29 | 2026-11-29T20:10:23+00:00 | — |
| ART-003 | raw-station-status | data/raw/station_status/citi_bike_stations_2018.parquet | sha256:2468bcecf7b03ac3a4b4326856acda46d35fe49ebfc70e702c8e757c6c1eab31 | kaggle.com/datasets/rosenthal/citi-bike-stations (CC BY 4.0, Ethan Rosenthal), downloaded 2026-11-29 | 2026-11-29T20:10:23+00:00 | — |
| ART-004 | raw-station-status | data/raw/station_status/citi_bike_stations_2019.parquet | sha256:6f450390cc9cbc5f672ef1f855890526c3815ed536d90d4b4da64a410c315a79 | kaggle.com/datasets/rosenthal/citi-bike-stations (CC BY 4.0, Ethan Rosenthal), downloaded 2026-11-29 | 2026-11-29T20:10:24+00:00 | — |
| ART-005 | raw-station-status | data/raw/station_status/citi_bike_stations_2020.parquet | sha256:63499531a2bc59cc1a8f0ae968a9154026e8eb0da7f70e5209b7712289598bf2 | kaggle.com/datasets/rosenthal/citi-bike-stations (CC BY 4.0, Ethan Rosenthal), downloaded 2026-11-29 | 2026-11-29T20:10:24+00:00 | — |
| ART-006 | raw-trips | data/raw/2013-citibike-tripdata.zip | sha256:4f9936239e741078da5c64206702240d15c5d57fdba2c16bb49b98f589b137b9 | s3.amazonaws.com/tripdata, downloaded 2026-11-29 | 2026-11-29T20:10:24+00:00 | — |
| ART-007 | raw-trips | data/raw/2014-citibike-tripdata.zip | sha256:0c8468df81be760a87605cf6f83d89b5c30714632b0f7486899673e7fb227878 | s3.amazonaws.com/tripdata, downloaded 2026-11-29 | 2026-11-29T20:10:24+00:00 | — |
| ART-008 | raw-trips | data/raw/2015-citibike-tripdata.zip | sha256:b6085d17d86d3f156bec59e76420a9d24a5fac83981a1634819be821968ed052 | s3.amazonaws.com/tripdata, downloaded 2026-11-29 | 2026-11-29T20:10:24+00:00 | — |
| ART-009 | raw-trips | data/raw/2016-citibike-tripdata.zip | sha256:3f2a47babfe48f1397247861867bd1a6057f62d4564d1285f9739eb4b5b25495 | s3.amazonaws.com/tripdata, downloaded 2026-11-29 | 2026-11-29T20:10:25+00:00 | — |
| ART-010 | raw-trips | data/raw/2017-citibike-tripdata.zip | sha256:d71ee823b0ef9fadf948a75b52ace6f6a5a363202f34e544f6092b80ab84241d | s3.amazonaws.com/tripdata, downloaded 2026-11-29 | 2026-11-29T20:10:25+00:00 | — |
| ART-011 | raw-trips | data/raw/2018-citibike-tripdata.zip | sha256:91f39eda364531181bb2b983afb69e6875106e5032c6d8418cee647115e386d7 | s3.amazonaws.com/tripdata, downloaded 2026-11-29 | 2026-11-29T20:10:25+00:00 | — |
| ART-012 | raw-trips | data/raw/2019-citibike-tripdata.zip | sha256:2e86870f91f51ea7f3a5209cba159e043f0507d9bae80137e4d7c0433a2b2354 | s3.amazonaws.com/tripdata, downloaded 2026-11-29 | 2026-11-29T20:10:26+00:00 | — |
| ART-013 | raw-trips | data/raw/2020-citibike-tripdata.zip | sha256:32f7d883b6a7afc505bde6f4d15b505efe85c691c9117bbf68824037417874ea | s3.amazonaws.com/tripdata, downloaded 2026-11-29 | 2026-11-29T20:10:26+00:00 | — |
| ART-014 | data-download-status | DATA_DOWNLOAD_STATUS.md | sha256:8d34fc4086bbe7f28c2d1d4262314e1f5275b0a71b2bdae9a3b2fb27421ec968 | Citi Bike live S3 listing; Kaggle status archive; NYCComptroller GBFS sample | 2026-11-30T21:30:10+00:00 | Timestamped inventory: 178/178 listed trip archives complete (45 NYC, 133 JC); five Kaggle station files and one March 2024 status sample present. |
| ART-015 | historical-station-status-supplement | data/external/citi_bike_gbfs_sample_202403.parquet | sha256:661221e1f6fc01ba6475cee61597e432fc0858689195b6c12255a6c005b52fc4 | NYCComptroller/citi-bike-gbfs sample-data branch dataset.parquet (GBFS snapshots) | 2026-11-30T21:02:37+00:00 | 1,812,548 rows; 2,212 stations; 820 snapshots from 2024-03-12 through 2024-03-23; incomplete short sample; local only, not in Git. |
