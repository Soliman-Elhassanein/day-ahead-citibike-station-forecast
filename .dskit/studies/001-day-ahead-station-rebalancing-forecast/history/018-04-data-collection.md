<!-- History entry: 018; IBM step: 04; Created: 2026-12-01T13:18:34+00:00; Reason: Six owner-requested Kaggle station archives for 2021–2026 finished successfully; verify files and record completion. -->

# 04 — Data Collection: Annual station-history download complete

Status: All six requested 2021–2026 Kaggle files downloaded. This entry supersedes the active-transfer state in entry 017.

Source and methods: Ethan Rosenthal's public Kaggle dataset, https://www.kaggle.com/datasets/rosenthal/citi-bike-stations ; listing and download APIs in entry 016. Existing download_station_status.py was run with --from 2021 --to 2026 in user service citibike-station-status-download.service. The service exited successfully and its log confirms all six complete. Total received: 18,317,454,998 bytes. Existing five 2016–2020 files are unchanged. All eleven annual files are now present locally.

Validation: each new file matches the previously recorded publisher size, begins and ends with PAR1, has readable PyArrow Parquet metadata with the expected row count, and has a SHA-256 computed over the entire file. These checks do not include decoding every data page, comparing against publisher SHA-256 checksums, or auditing station-hour coverage. Dataset attribution remains as previously recorded (CC BY 4.0); raw data remain Git-ignored.

| File | Bytes | Rows (metadata) | SHA-256 |
|---|---:|---:|---|
| citi_bike_stations_2021.parquet | 1765598073 | 394010533 | 0300195396904cd1e7336f5aec8dc6078f658d2e7667c58d004a5ad91e10b753 |
| citi_bike_stations_2022.parquet | 2153579269 | 443907481 | 3285342f7808112eb0a7bd547922f6e81f889280e7b569a93a55e334246002e0 |
| citi_bike_stations_2023.parquet | 2656215530 | 524126091 | e3008487e25c71b74d56a314731de42bb4cf2cf3629e66dbe9e2c08105a8300d |
| citi_bike_stations_2024.parquet | 4234418129 | 584142733 | 962ddf06a08ab290ff2f2082b90907defe16bb459d0998f128bacc39235b0a0e |
| citi_bike_stations_2025.parquet | 4346690749 | 593469003 | 9663160362d1ccb94431f79134b2dd197116e4b8a5b0c7a20126a185dc859209 |
| citi_bike_stations_2026.parquet | 3160953248 | 469086327 | cd6ad64ea6ed15278c7ecc3857e6bde16417dc5a16f144c69450930e85fd5082 |

The 2021–2025 files span their respective calendar years by fetched_at footer extrema. The 2026 file spans January 1 through September 27, not year-end. October 2026 Max Halford data previously downloaded is a separate supplement; other alternative monthly/GitHub archives have not been bulk-collected.

Next: assess station-hour completeness, identity changes, capacity, geography, operability, source semantics and date splits before preparing forecast labels. Missing intervals must remain unknown, not negative outcomes. No model has run, and data sufficiency is not yet passed.
