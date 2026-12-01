<!-- History entry: 014; IBM step: 04; Created: 2026-12-01T08:54:43+00:00; Reason: Recovered MacWright combined Parquet and companion metadata from July 2023 Wayback captures; document actual coverage and limitations. -->

# 04 — Data Collection: Recovered MacWright station snapshots

Status: Public archive recovery succeeded for one short sample. Continuous history through 2026 remains unavailable from this source. No model or prepared labels were created.

## Source and recovery

Owner/collector: Tom MacWright. Source project: https://github.com/tmcw/bikesharecharts at commit c49733b9326b8de10296f94e3638a015ee4e6b60. Original description: https://macwright.com/2023/09/17/bikeshare-1 ; later processing notes: https://macwright.com/2024/10/14/bikeshare-notes .

The Observable notebook at https://observablehq.com/@tmcw/bikeshare-charts loads per-station Parquet files from parquet.bikesharecharts.com. Git history also reveals an older combined file at data.bikesharecharts.com/data.parquet. Both hosts currently fail DNS resolution (confirmed by local lookup and Google's public DNS NXDOMAIN response).

Wayback CDX lists one combined file capture, 20230716190844. Retrieved that original replay successfully: it begins/ends with Parquet markers and DuckDB reads the full table. The site metadata and integer-ID map were recovered from the contemporaneous site capture. Replay requests for metadata used timestamp 20230716190838 (Wayback may redirect to the nearest actual capture). Bytes saved are response bodies after any transport decompression.

## Observed contents and checks

- 13,669,157-byte Parquet; 4,938,973 rows; 1,914 distinct exported integer station codes.
- UTC timestamps from 2023-06-29 13:15 through 2023-07-08 13:05 (the collector derives them from GBFS Unix timestamps). 2,588 distinct snapshot timestamps.
- Fields: station_ids, num_bikes_available, num_ebikes_available, num_bikes_disabled, num_docks_available, times. Collector source subtracts e-bikes from the GBFS available-bike total for num_bikes_available; confirm encoding/version before analysis.
- 5,718 duplicate station-code/time rows by count minus distinct keys; do not treat as independent readings or silently deduplicate without review.
- Six gaps between distinct system timestamps exceed five minutes; largest is ten minutes. These are system-level checks, not proof of station-level completeness.
- Archived lookup contains 1,907 IDs and matches the repository's web/static/id_map.json. Seven observed codes (1908–1914), covering 2,839 rows, have no match. Other matches still need validation against the export's identity assignment before trip joins.
- Metadata has GBFS last_updated=1688258105. It is a point-in-time station description, not continuous capacity history.
- The later September lookup has 2,102 entries; it must not replace the contemporaneous map without proving integer assignment stability.

## Other recovery routes

Wayback CDX domain searches found no per-station Parquet captures; the parquet subdomain lists only id_map.json. Main-domain captures include station metadata and application assets. Git's complete public history contains code and metadata but no Parquet; there are no public releases or forks. The notebook loads its station histories externally, so its saved attachment does not recover the time series. The collector's rclone command refers to an R2 remote, not a public bucket URL. Do not infer public access from its account or bucket identifier.

Full-download issue https://github.com/tmcw/bikesharecharts/issues/8 remains open. The October 2024 post establishes later project work, not the date coverage or availability of its private stored snapshots. No evidence establishes collection through 2026.

## Governance and sufficiency

The files stay local and Git-ignored. No repository license file was found; analytical reuse terms remain unresolved. This recovery can support source assessment of about nine days in 2023, subject to identity, duplicate, field-semantic and coverage checks. It does not close the multi-year station-history gap, does not expand the approved NYC analytical population to Jersey City, and does not pass the overall data-sufficiency gate.

Next action: check lookup identity against matching historical exporter code before joining trips; seek further public snapshots or obtain the collector's date inventory and reuse terms directly if the owner chooses to contact him.

## Saved source files

- `data/external/macwright_bikesharecharts_2023/station_status_20230629_20230708.parquet` (13669157 bytes); SHA-256 `fa8acd85ee6dac8406d086df8fc4a0276e91410a4624817f32421e48a5a811f5`; source: https://web.archive.org/web/20230716190844id_/https://data.bikesharecharts.com/data.parquet
- `data/external/macwright_bikesharecharts_2023/id_map.json` (82003 bytes); SHA-256 `6dc3f82ad840ccf141925152a149b45140044e32a8c119147c370218801ef16e`; source: https://web.archive.org/web/20230716190838id_/https://bikesharecharts.com/id_map.json
- `data/external/macwright_bikesharecharts_2023/station_information.json` (1044221 bytes); SHA-256 `9d00b22555bb439450af4eb6ad8b2a9c9e59a3ae2e2c779fccf0aa15df64b0c7`; source: https://web.archive.org/web/20230716190838id_/https://bikesharecharts.com/station_information.json
- `data/external/macwright_bikesharecharts_2023/station_information_array.json` (1321071 bytes); SHA-256 `1ba8792472a9406e67a766b1b728cbbd4362fb10fb463397593b56815b8c1aff`; source: https://web.archive.org/web/20230716190838id_/https://bikesharecharts.com/station_information_array.json
