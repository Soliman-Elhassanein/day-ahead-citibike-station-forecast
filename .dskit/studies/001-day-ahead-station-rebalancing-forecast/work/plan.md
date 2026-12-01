# Work Plan — Day-ahead station rebalancing forecast

Keep this table current. Use one durable row per independently verifiable unit of
data-science work. Never erase completed or abandoned work; update its status and
evidence.

| ID | Status | Depends on | IBM Stage | Work item | Evidence |
|---|---|---|---|---|---|
| W-001 | In progress | — | Business Understanding | Record objective, scope, thresholds and success rule; get owner approval | history/003-01-business-understanding.md (approved 2026-11-30; open items remain) |
| W-002 | In progress | W-001 | Analytic Approach | Approve target, baselines, measures and validation | history/019-02-analytic-approach.md (forecast framing approved 2026-11-30; Spark processing required 2026-12-01; model/evaluation choices remain open) |
| W-003 | In progress | W-002 | Data Requirements | Specify target data, source APIs, time/geographic coverage, quality and governance | history/015-03-data-requirements.md (source coverage corrected; station-period, capacity and minimum coverage decisions remain open) |
| W-004 | In progress | W-003 | Data Collection | Register and fingerprint trip data (2013–2020 already downloaded, before this study) and any new data | history/012-04-data-collection.md; DATA_DOWNLOAD_STATUS.md / ART-014 (178/178 listed trip archives size-checked; five Kaggle station files and one 2024 status sample present); artifacts/manifest.md (13 original raw files plus the supplemental Parquet fingerprinted; expanded ZIPs not all independently fingerprinted) |
| W-008 | Done | W-004 | Data Collection | Broaden station-history source search and verify public access | history/016-04-data-collection.md; artifacts/station-source-search-20261201.json; 2021–2026 Kaggle footers verified; Max Halford samples read |
| W-009 | Done | W-008 | Data Collection | Download missing 2021–2026 station files and check size, markers, metadata and fingerprints | history/018-04-data-collection.md; ART-024–ART-029; six complete files, 18.32 GB; coverage audit still pending |
| W-007 | In progress | W-004 | Data Collection | Recover and assess MacWright station-history source | history/014-04-data-collection.md; ART-016–ART-019; short 2023 sample recovered, identity and reuse checks open |
| W-005 | In progress | W-004, W-011 | Data Understanding | Use Spark for the full station-hour coverage audit; review earlier notebook evidence | notebooks/station_status.ipynb; history/019-02-analytic-approach.md; [TODO: stage 05 record] |
| W-006 | Proposed | W-002 | Analytic Approach | Decide probability cut-off, success criteria, measures, unmet-need definition, model, baselines, data periods and station scope | [TODO: owner decisions] |
| W-010 | Done | — | Analytic Approach | Record owner decision to treat the study as large-data work using Spark | history/019-02-analytic-approach.md; .dskit/memory/principles.md |
| W-011 | Ready | W-010 | Data Preparation | Inspect resources, pin compatible PySpark runtime, and verify bounded Parquet read/aggregation | Planned; environment and pipeline implementation pending |

Allowed statuses: `Proposed`, `Ready`, `In progress`, `Blocked`, `Done`, `Abandoned`.
