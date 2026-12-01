<!-- History entry: 017; IBM step: 04; Created: 2026-12-01T09:13:58+00:00; Reason: Owner requested download of six missing Kaggle station-history files (2021–2026); resumable background transfer started. -->

# 04 — Data Collection: Requested annual station-history download

Status: In progress. Owner requested the six missing Kaggle annual station files after the source search. This is a live-transfer snapshot, not a completion record.

Source, permission and source-metadata checks are documented in entries 015–016. Target filenames are citi_bike_stations_2021.parquet through citi_bike_stations_2026.parquet, 18,317,454,998 bytes total. The 2026 file ends September 27 by footer statistics; collection does not imply gap-free station-hour coverage.

## Execution and checks

Command: `.venv/bin/python -u download_station_status.py --from 2021 --to 2026`. Existing downloader code is unchanged. Four concurrent downloads, resumable .part files, final expected-size checks and PAR1 start/end marker checks. Full SHA-256 registration and deeper integrity checks remain pending until completion.

The initial foreground process was moved to a transient user service, preserving partial files:

- Unit: `citibike-station-status-download.service`.
- Inspect: `systemctl --user status citibike-station-status-download`.
- Log: `/tmp/citibike-station-download-2021-2026.log`.
- Destination: `data/raw/station_status/` (Git-ignored).
- Service remains active after the chat turn; it does not survive a reboot. The same command resumes partials after an interruption.
- Existing 2016–2020 files are outside this selected range. Supplemental alternative archives were not queued by this run.

## Snapshot

Checked at 2026-12-01T09:13:58.534467+00:00.

| File | Expected bytes | Local bytes at snapshot | State |
|---|---:|---:|---|
| citi_bike_stations_2021.parquet | 1765598073 | 67133440 | Partial / transferring |
| citi_bike_stations_2022.parquet | 2153579269 | 50831360 | Partial / transferring |
| citi_bike_stations_2023.parquet | 2656215530 | 101261312 | Partial / transferring |
| citi_bike_stations_2024.parquet | 4234418129 | 68923392 | Partial / transferring |
| citi_bike_stations_2025.parquet | 4346690749 | 0 | Queued |
| citi_bike_stations_2026.parquet | 3160953248 | 0 | Queued |

Next: monitor service completion; verify six expected sizes, read Parquet metadata, compute SHA-256 fingerprints, register full snapshots, and refresh the inventory. Station-hour sufficiency remains a separate check.
