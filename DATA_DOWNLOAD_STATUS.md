# Data download inventory

**Snapshot:** 2026-11-30T23:30:10+02:00 (Africa/Cairo). Trip archive file sizes were compared with the current public S3 listing; no Citi Bike downloader process was active when this snapshot was created.


**Latest station download check (2026-12-01T13:19:13.084693+00:00): all eleven Kaggle annual files for 2016–2026 are local. The six later files finished (18.32 GB), matching expected sizes and Parquet markers; metadata and full-file SHA-256 checks are recorded. The 2026 annual file ends September 27. Earlier progress sections below are historical snapshots.**

## Summary

| Geography | S3 archives | Complete | Partial | Not downloaded | Size mismatch |
|---|---:|---:|---:|---:|---:|
| NYC | 45 | 45 | 0 | 0 | 0 |
| Jersey City | 133 | 133 | 0 | 0 | 0 |
| **Total** | **178** | **178** | **0** | **0** | **0** |

The current listing contains **33.08 GB** of compressed archives across 45 NYC and 133 `JC-` files.

## NYC trip archives

Source: [Citi Bike System Data](https://citibikenyc.com/system-data), public [S3 tripdata bucket](https://s3.amazonaws.com/tripdata/index.html), listed using `https://s3.amazonaws.com/tripdata?list-type=2`. `JC-` files are separate Jersey City trip records; the approved station population remains NYC.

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
| `202512-citibike-tripdata.zip` | 407790791 | 407790791 | Complete |
| `202601-citibike-tripdata.zip` | 353829139 | 353829139 | Complete |
| `202602-citibike-tripdata.zip` | 237639864 | 237639864 | Complete |
| `202603-citibike-tripdata.zip` | 574841304 | 574841304 | Complete |
| `202604-citibike-tripdata.zip` | 164592563 | 164592563 | Complete |
| `202605-citibike-tripdata.zip` | 916981226 | 916981226 | Complete |
| `202606-citibike-tripdata.zip` | 1051241498 | 1051241498 | Complete |
| `202607-citibike-tripdata.zip` | 974302094 | 974302094 | Complete |
| `202608-citibike-tripdata.zip` | 1024034405 | 1024034405 | Complete |
| `202609-citibike-tripdata.zip` | 972151835 | 972151835 | Complete |
| `202610-citibike-tripdata.zip` | 314905579 | 314905579 | Complete |

## Jersey City trip archives

Source: [Citi Bike System Data](https://citibikenyc.com/system-data), public [S3 tripdata bucket](https://s3.amazonaws.com/tripdata/index.html), listed using `https://s3.amazonaws.com/tripdata?list-type=2`. `JC-` files are separate Jersey City trip records; the approved station population remains NYC.

| File | Expected bytes | Local bytes | Status |
|---|---:|---:|---|
| `JC-201509-citibike-tripdata.csv.zip` | 127657 | 127657 | Complete |
| `JC-201510-citibike-tripdata.csv.zip` | 366062 | 366062 | Complete |
| `JC-201511-citibike-tripdata.csv.zip` | 288054 | 288054 | Complete |
| `JC-201512-citibike-tripdata.csv.zip` | 227741 | 227741 | Complete |
| `JC-201601-citibike-tripdata.csv.zip` | 144314 | 144314 | Complete |
| `JC-201602-citibike-tripdata.csv.zip` | 159787 | 159787 | Complete |
| `JC-201603-citibike-tripdata.csv.zip` | 259577 | 259577 | Complete |
| `JC-201604-citibike-tripdata.csv.zip` | 311199 | 311199 | Complete |
| `JC-201605-citibike-tripdata.csv.zip` | 369535 | 369535 | Complete |
| `JC-201606-citibike-tripdata.csv.zip` | 452907 | 452907 | Complete |
| `JC-201607-citibike-tripdata.csv.zip` | 465773 | 465773 | Complete |
| `JC-201608-citibike-tripdata.csv.zip` | 666337 | 666337 | Complete |
| `JC-201609-citibike-tripdata.csv.zip` | 652630 | 652630 | Complete |
| `JC-201610-citibike-tripdata.csv.zip` | 581361 | 581361 | Complete |
| `JC-201611-citibike-tripdata.csv.zip` | 434377 | 434377 | Complete |
| `JC-201612-citibike-tripdata.csv.zip` | 304997 | 304997 | Complete |
| `JC-201701-citibike-tripdata.csv.zip` | 260769 | 260769 | Complete |
| `JC-201702-citibike-tripdata.csv.zip` | 281945 | 281945 | Complete |
| `JC-201703-citibike-tripdata.csv.zip` | 246627 | 246627 | Complete |
| `JC-201704-citibike-tripdata.csv.zip` | 442528 | 442528 | Complete |
| `JC-201705-citibike-tripdata.csv.zip` | 541466 | 541466 | Complete |
| `JC-201706-citibike-tripdata.csv.zip` | 662240 | 662240 | Complete |
| `JC-201707-citibike-tripdata.csv.zip` | 692715 | 692715 | Complete |
| `JC-201708 citibike-tripdata.csv.zip` | 727994 | 727994 | Complete |
| `JC-201709-citibike-tripdata.csv.zip` | 683286 | 683286 | Complete |
| `JC-201710-citibike-tripdata.csv.zip` | 720077 | 720077 | Complete |
| `JC-201711-citibike-tripdata.csv.zip` | 488743 | 488743 | Complete |
| `JC-201712-citibike-tripdata.csv.zip` | 331501 | 331501 | Complete |
| `JC-201801-citibike-tripdata.csv.zip` | 335740 | 335740 | Complete |
| `JC-201802-citibike-tripdata.csv.zip` | 397953 | 397953 | Complete |
| `JC-201803-citibike-tripdata.csv.zip` | 453590 | 453590 | Complete |
| `JC-201804-citibike-tripdata.csv.zip` | 628954 | 628954 | Complete |
| `JC-201805-citibike-tripdata.csv.zip` | 909305 | 909305 | Complete |
| `JC-201806-citibike-tripdata.csv.zip` | 1078776 | 1078776 | Complete |
| `JC-201807-citibike-tripdata.csv.zip` | 1114006 | 1114006 | Complete |
| `JC-201808-citibike-tripdata.csv.zip` | 1165898 | 1165898 | Complete |
| `JC-201809-citibike-tripdata.csv.zip` | 1029196 | 1029196 | Complete |
| `JC-201810-citibike-tripdata.csv.zip` | 1025727 | 1025727 | Complete |
| `JC-201811-citibike-tripdata.csv.zip` | 655752 | 655752 | Complete |
| `JC-201812-citibike-tripdata.csv.zip` | 533878 | 533878 | Complete |
| `JC-201901-citibike-tripdata.csv.zip` | 517665 | 517665 | Complete |
| `JC-201902-citibike-tripdata.csv.zip` | 491166 | 491166 | Complete |
| `JC-201903-citibike-tripdata.csv.zip` | 623509 | 623509 | Complete |
| `JC-201904-citibike-tripdata.csv.zip` | 867370 | 867370 | Complete |
| `JC-201905-citibike-tripdata.csv.zip` | 931693 | 931693 | Complete |
| `JC-201906-citibike-tripdata.csv.zip` | 1018935 | 1018935 | Complete |
| `JC-201907-citibike-tripdata.csv.zip` | 1131502 | 1131502 | Complete |
| `JC-201908-citibike-tripdata.csv.zip` | 1258122 | 1258122 | Complete |
| `JC-201909-citibike-tripdata.csv.zip` | 1271064 | 1271064 | Complete |
| `JC-201910-citibike-tripdata.csv.zip` | 1091154 | 1091154 | Complete |
| `JC-201911-citibike-tripdata.csv.zip` | 799781 | 799781 | Complete |
| `JC-201912-citibike-tripdata.csv.zip` | 517583 | 517583 | Complete |
| `JC-202001-citibike-tripdata.csv.zip` | 679086 | 679086 | Complete |
| `JC-202002-citibike-tripdata.csv.zip` | 599276 | 599276 | Complete |
| `JC-202003-citibike-tripdata.csv.zip` | 465329 | 465329 | Complete |
| `JC-202004-citibike-tripdata.csv.zip` | 246177 | 246177 | Complete |
| `JC-202005-citibike-tripdata.csv.zip` | 655725 | 655725 | Complete |
| `JC-202006-citibike-tripdata.csv.zip` | 968484 | 968484 | Complete |
| `JC-202007-citibike-tripdata.csv.zip` | 1017946 | 1017946 | Complete |
| `JC-202008-citibike-tripdata.csv.zip` | 1137151 | 1137151 | Complete |
| `JC-202009-citibike-tripdata.csv.zip` | 1419708 | 1419708 | Complete |
| `JC-202010-citibike-tripdata.csv.zip` | 798066 | 798066 | Complete |
| `JC-202011-citibike-tripdata.csv.zip` | 569245 | 569245 | Complete |
| `JC-202012-citibike-tripdata.csv.zip` | 315012 | 315012 | Complete |
| `JC-202101-citibike-tripdata.csv.zip` | 313806 | 313806 | Complete |
| `JC-202102-citibike-tripdata.csv.zip` | 145668 | 145668 | Complete |
| `JC-202103-citibike-tripdata.csv.zip` | 473774 | 473774 | Complete |
| `JC-202104-citibike-tripdata.csv.zip` | 650251 | 650251 | Complete |
| `JC-202105-citibike-tripdata.csv.zip` | 1251415 | 1251415 | Complete |
| `JC-202106-citibike-tripdata.csv.zip` | 2040770 | 2040770 | Complete |
| `JC-202107-citibike-tripdata.csv.zip` | 2433412 | 2433412 | Complete |
| `JC-202108-citibike-tripdata.csv.zip` | 2741053 | 2741053 | Complete |
| `JC-202109-citibike-tripdata.csv.zip` | 2838400 | 2838400 | Complete |
| `JC-202110-citibike-tripdata.csv.zip` | 2599580 | 2599580 | Complete |
| `JC-202111-citibike-tripdata.csv.zip` | 1690220 | 1690220 | Complete |
| `JC-202112-citibike-tripdata.csv.zip` | 1428830 | 1428830 | Complete |
| `JC-202201-citibike-tripdata.csv.zip` | 761399 | 761399 | Complete |
| `JC-202202-citibike-tripdata.csv.zip` | 941223 | 941223 | Complete |
| `JC-202203-citibike-tripdata.csv.zip` | 1483922 | 1483922 | Complete |
| `JC-202204-citibike-tripdata.csv.zip` | 1846802 | 1846802 | Complete |
| `JC-202205-citibike-tripdata.csv.zip` | 2338499 | 2338499 | Complete |
| `JC-202206-citibike-tripdata.csv.zip` | 3049187 | 3049187 | Complete |
| `JC-202208-citibike-tripdata.csv.zip` | 3383290 | 3383290 | Complete |
| `JC-202209-citibike-tripdata.csv.zip` | 3378664 | 3378664 | Complete |
| `JC-202210-citibike-tripdata.csv.zip` | 2936981 | 2936981 | Complete |
| `JC-202211-citibike-tripdata.csv.zip` | 2297919 | 2297919 | Complete |
| `JC-202212-citibike-tripdata.csv.zip` | 1669840 | 1669840 | Complete |
| `JC-202301-citibike-tripdata.csv.zip` | 1864344 | 1864344 | Complete |
| `JC-202302-citibike-tripdata.csv.zip` | 1739162 | 1739162 | Complete |
| `JC-202303-citibike-tripdata.csv.zip` | 2012073 | 2012073 | Complete |
| `JC-202304-citibike-tripdata.csv.zip` | 2519340 | 2519340 | Complete |
| `JC-202305-citibike-tripdata.csv.zip` | 3220438 | 3220438 | Complete |
| `JC-202306-citibike-tripdata.csv.zip` | 3334811 | 3334811 | Complete |
| `JC-202307-citibike-tripdata.csv.zip` | 3477609 | 3477609 | Complete |
| `JC-202308-citibike-tripdata.csv.zip` | 3945921 | 3945921 | Complete |
| `JC-202309-citibike-tripdata.csv.zip` | 3195689 | 3195689 | Complete |
| `JC-202310-citibike-tripdata.csv.zip` | 3274658 | 3274658 | Complete |
| `JC-202311-citibike-tripdata.csv.zip` | 2764396 | 2764396 | Complete |
| `JC-202312-citibike-tripdata.csv.zip` | 2083442 | 2083442 | Complete |
| `JC-202401-citibike-tripdata.csv.zip` | 1883296 | 1883296 | Complete |
| `JC-202402-citibike-tripdata.csv.zip` | 1908683 | 1908683 | Complete |
| `JC-202403-citibike-tripdata.csv.zip` | 2308314 | 2308314 | Complete |
| `JC-202404-citibike-tripdata.csv.zip` | 2810050 | 2810050 | Complete |
| `JC-202405-citibike-tripdata.csv.zip` | 3238096 | 3238096 | Complete |
| `JC-202406-citibike-tripdata.csv.zip` | 4413867 | 4413867 | Complete |
| `JC-202407-citibike-tripdata.csv.zip` | 4198201 | 4198201 | Complete |
| `JC-202408-citibike-tripdata.csv.zip` | 3530848 | 3530848 | Complete |
| `JC-202409-citibike-tripdata.csv.zip` | 4140046 | 4140046 | Complete |
| `JC-202410-citibike-tripdata.csv.zip` | 4028203 | 4028203 | Complete |
| `JC-202411-citibike-tripdata.csv.zip` | 2801836 | 2801836 | Complete |
| `JC-202412-citibike-tripdata.csv.zip` | 2012198 | 2012198 | Complete |
| `JC-202501-citibike-tripdata.csv.zip` | 1742971 | 1742971 | Complete |
| `JC-202502-citibike-tripdata.csv.zip` | 1608676 | 1608676 | Complete |
| `JC-202503-citibike-tripdata.csv.zip` | 2691428 | 2691428 | Complete |
| `JC-202504-citibike-tripdata.csv.zip` | 2818397 | 2818397 | Complete |
| `JC-202505-citibike-tripdata.csv.zip` | 3096305 | 3096305 | Complete |
| `JC-202506-citibike-tripdata.csv.zip` | 3493084 | 3493084 | Complete |
| `JC-202507-citibike-tripdata.csv.zip` | 3883467 | 3883467 | Complete |
| `JC-202508-citibike-tripdata.csv.zip` | 3654182 | 3654182 | Complete |
| `JC-202509-citibike-tripdata.csv.zip` | 4251679 | 4251679 | Complete |
| `JC-202510-citibike-tripdata.zip` | 3599746 | 3599746 | Complete |
| `JC-202511-citibike-tripdata.csv.zip` | 2681589 | 2681589 | Complete |
| `JC-202512-citibike-tripdata.csv.zip` | 1733900 | 1733900 | Complete |
| `JC-202601-citibike-tripdata.zip` | 1441549 | 1441549 | Complete |
| `JC-202602-citibike-tripdata.csv.zip` | 958731 | 958731 | Complete |
| `JC-202603-citibike-tripdata.csv.zip` | 2228453 | 2228453 | Complete |
| `JC-202604-citibike-tripdata.zip` | 2926810 | 2926810 | Complete |
| `JC-202605-citibike-tripdata.csv.zip` | 3446290 | 3446290 | Complete |
| `JC-202606-citibike-tripdata.csv.zip` | 3703598 | 3703598 | Complete |
| `JC-202607-citibike-tripdata.csv.zip` | 3878108 | 3878108 | Complete |
| `JC-202608-citibike-tripdata.csv.zip` | 3994745 | 3994745 | Complete |
| `JC-202609-citibike-tripdata.csv.zip` | 3713499 | 3713499 | Complete |
| `JC-202610-citibike-tripdata.zip` | 4599971 | 4599971 | Complete |

## Historical station-status data

| File | Local bytes | Status |
|---|---:|---|
| `citi_bike_stations_2016.parquet` | 145211571 | Present |
| `citi_bike_stations_2017.parquet` | 419879831 | Present |
| `citi_bike_stations_2018.parquet` | 676240148 | Present |
| `citi_bike_stations_2019.parquet` | 746390275 | Present |
| `citi_bike_stations_2020.parquet` | 1250342395 | Present |
| `data/external/citi_bike_gbfs_sample_202403.parquet` | 10853196 | Present (supplemental sample; SHA-256 `661221e1f6fc01ba6475cee61597e432fc0858689195b6c12255a6c005b52fc4`) |

The five Kaggle Parquet files cover 2016-09-18 through 2020-12-31. The NYC Comptroller GitHub sample is a separate 2024-03-12 through 2024-03-23 extract: 1,812,548 rows, 2,212 station IDs, and 820 snapshots. It is not continuous history, and the GitHub repository has no license declared at its root; it remains local and out of Git pending terms review.

The NYC Comptroller report describes a separate June-July 2023 GBFS capture, but no raw capture from that period was collected here. Citi Bike GBFS feeds provide current status, not a past archive. The local station-status history therefore still has large gaps after 2020; the 2024 sample cannot support continuous post-2020 evaluation.

All trip archives and station-status data remain local under `data/` and are excluded from Git. Complete trip archives passed the downloader size check against S3; the expanded archives have not all received independent `unzip -t` checks or SHA-256 fingerprints.


## Supplemental recovery — MacWright archive (2026-12-01)

Recovered a public Wayback copy of MacWright's combined station-status Parquet, plus its archived lookup and metadata, under `data/external/macwright_bikesharecharts_2023/`. This is separate from the original trip-size snapshot above.

- Station readings: **4,938,973 rows**, **1,914 exported station codes**, **2023-06-29 13:15 to 2023-07-08 13:05 UTC**, 2,588 snapshot timestamps.
- Lookup: 1,907 mapped codes; seven observed codes remain unmapped. There are 5,718 duplicate station-time rows and six system timestamp gaps over five minutes.
- Original file: https://data.bikesharecharts.com/data.parquet (host no longer resolves). Recovered copy: https://web.archive.org/web/20230716190844id_/https://data.bikesharecharts.com/data.parquet .
- No later per-station Parquet files were found in the queried Wayback index. Continuous coverage through 2026 is not established. Reuse terms and identity/field checks remain open.
- Full provenance and hashes: `.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/014-04-data-collection.md`. Raw files remain out of Git.


## Verified missing station-status files — 2026-12-01

Source: [Ethan Rosenthal / Kaggle](https://www.kaggle.com/datasets/rosenthal/citi-bike-stations). Listing API: `https://www.kaggle.com/api/v1/datasets/list/rosenthal/citi-bike-stations`. The earlier 2016–2020 range describes local files, not the full online source.

| File | Expected bytes | Last fetched_at (UTC, footer statistics) | State |
|---|---:|---|---|
| `citi_bike_stations_2021.parquet` | 1765598073 | 2021-12-31 23:58:23+00:00 | Not downloaded in full; footer checked |
| `citi_bike_stations_2022.parquet` | 2153579269 | 2022-12-31 23:58:22+00:00 | Not downloaded in full; footer checked |
| `citi_bike_stations_2023.parquet` | 2656215530 | 2023-12-31 23:58:22+00:00 | Not downloaded in full; footer checked |
| `citi_bike_stations_2024.parquet` | 4234418129 | 2024-12-31 23:58:22+00:00 | Not downloaded in full; footer checked |
| `citi_bike_stations_2025.parquet` | 4346690749 | 2025-12-31 23:58:22+00:00 | Not downloaded in full; footer checked |
| `citi_bike_stations_2026.parquet` | 3160953248 | 2026-09-27 23:58:30.172000+00:00 | Not downloaded in full; footer checked |

The existing command `.venv/bin/python download_station_status.py --from 2021 --to 2026` downloads these six files. It was not run in this source investigation. Matching footer min/max dates do not prove gap-free station-hour coverage.

Additional verified sources:

- [Max Halford monthly archive](https://github.com/MaxHalford/bike-sharing-history/blob/main/ARCHIVES.md): 28 NYC objects, 461.03 MB total, for April and August–December 2024, all months of 2025 and January–October 2026. Three monthly samples (April 2024, January 2025, October 2026) were downloaded to `data/external/station_source_checks_20261201/`; other months are not local.
- [dlevine01/archive-citibike-gbfs](https://github.com/dlevine01/archive-citibike-gbfs) and [archive-citibike-gbfs-1](https://github.com/dlevine01/archive-citibike-gbfs-1): raw 2023 snapshots, combined filename span May 26–September 10; not bulk-downloaded.
- [Juliariec](https://github.com/juliariec/citibike-data): March 23–August 2, 2024; [C.J. Robinson](https://github.com/cj-robinson/citi-bike-gbfs): October 16, 2024–February 26, 2025; not bulk-downloaded.
- [J.K. Yeaton](https://github.com/jkyeaton/recording-citi-bike-gbfs): June 26, 2025–November 30, 2026 by filename extrema and endpoint JSON; later months sparse, not bulk-downloaded.

Full verification, source limits and machine-readable evidence: `.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/016-04-data-collection.md` and `artifacts/station-source-search-20261201.json`. Source availability is now much broader than previously recorded; full-file integrity and station-level completeness remain unchecked for the six annual files.


## Active station-history transfer — 2026-12-01T09:13:58.534467+00:00

The owner requested the six missing 2021–2026 Kaggle annual files. Downloading with four concurrent, resumable transfers under user service `citibike-station-status-download.service`. Total target size: 18.32 GB. The source-check table above records their previously absent state; this newer snapshot records the active run.

| File | Expected bytes | Bytes at snapshot | State |
|---|---:|---:|---|
| citi_bike_stations_2021.parquet | 1765598073 | 67133440 | Partial / transferring |
| citi_bike_stations_2022.parquet | 2153579269 | 50831360 | Partial / transferring |
| citi_bike_stations_2023.parquet | 2656215530 | 101261312 | Partial / transferring |
| citi_bike_stations_2024.parquet | 4234418129 | 68923392 | Partial / transferring |
| citi_bike_stations_2025.parquet | 4346690749 | 0 | Queued |
| citi_bike_stations_2026.parquet | 3160953248 | 0 | Queued |

Log: `/tmp/citibike-station-download-2021-2026.log`. No full-transfer completion is claimed. Refresh after the service finishes; raw files remain out of Git.


## Station-history transfer complete

Verified 2026-12-01T13:19:13.084693+00:00. All six requested annual files are complete, with no partial files remaining for this batch. Service exited successfully.

| File | Expected and local bytes | State |
|---|---:|---|
| `citi_bike_stations_2021.parquet` | 1765598073 | Complete |
| `citi_bike_stations_2022.parquet` | 2153579269 | Complete |
| `citi_bike_stations_2023.parquet` | 2656215530 | Complete |
| `citi_bike_stations_2024.parquet` | 4234418129 | Complete |
| `citi_bike_stations_2025.parquet` | 4346690749 | Complete |
| `citi_bike_stations_2026.parquet` | 3160953248 | Complete |

All eleven Kaggle annual files (2016–2026) are now present. Size, PAR1 marker, metadata and SHA-256 evidence are recorded in `.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/018-04-data-collection.md` and artifact manifest entries ART-024–ART-029. The annual 2026 file ends September 27; full station-hour coverage is not yet audited. Alternative sources remain separate from this completed download batch.

## The Open Bus station snapshots

All 45 published raw monthly station files from March 2015 through November 2018
are downloaded and verified, totaling 2,738,319,636 bytes. The raw tables are in
`data/external/the_open_bus/bikeshare_nyc/`. The [file manifest](reports/open_bus_station_archive.json)
records each source URL, size, and SHA-256. The December 2015 file contains
readings for December 30 and 31 only. [Source archive](https://www.theopenbus.com/raw-data.html)
