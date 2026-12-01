<!-- History entry: 013; IBM step: 03; Created: 2026-12-01T08:54:10+00:00; Reason: Investigate MacWright station-status archive recovery requested by owner; define recovered sample scope and identity checks. -->

# 03 — Data Requirements: Recover MacWright station history

Status: Supplemental source investigation requested by owner. Existing NYC population, forecast targets, and unresolved study decisions remain as recorded in entry 011.

- Purpose: recover publicly shared historical station inventory for coursework, to assess possible post-2020 label coverage.
- Required fields: station identity, observation time, available bikes and docks; preserve e-bike and disabled-bike counts when supplied. Unit: station snapshot.
- Source: Tom MacWright's bikesharecharts project and public Internet Archive captures. The recovered combined Parquet is a short 2023 sample, not evidence of continuous collection through 2026.
- Preserve the original Parquet and companion station lookup/metadata without transformation under ignored data/external. Record URLs, capture dates, byte sizes and SHA-256 hashes. No raw data goes into Git.
- Verify actual time span, station codes, duplicate station-time rows, system snapshot gaps, and lookup coverage before considering this sample as labels. Do not use unmapped codes or assume a later lookup preserves assigned integer identities.
- Timestamp encoding and field semantics must be checked against the matching collector code. Station timestamps originate from GBFS Unix time; report UTC. Do not assume historical capacity from later live metadata.
- Access: publicly replayable archived downloads, no credentials. No license file is present in the source repository; preserve locally for source assessment, with analytical reuse terms unresolved.
- Sufficiency: this source cannot satisfy continuous post-2020 requirements unless additional dated files are recovered and checked. No model training or evaluation is authorized by this collection check.
