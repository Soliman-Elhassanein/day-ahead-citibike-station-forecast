<!-- History entry: 015; IBM step: 03; Created: 2026-12-01T09:07:57+00:00; Reason: Broad web, Reddit and GitHub investigation found Kaggle annual station files for 2021–2026; correct prior source-coverage claim using live listing and Parquet footer evidence. -->

# 03 — Data Requirements: Corrected historical station source coverage

Status: Source discovery correction. This entry supersedes statements in entries 011–014 that post-2020 station history is unavailable from the Kaggle source. It does not claim that the later files are locally collected or gap-free.

## Required evidence and source scope

- Keep the NYC station × hour forecasting question, midnight cutoff, 14-day input window and observed empty/full outcomes. Preserve the approved population; filter any NJ stations by a documented geographic rule rather than assuming feed scope is NYC-only.
- Required historical fields: station identity, collection timestamp, bikes/docks available, operability, and date-appropriate metadata/capacity. Full timestamps must retain UTC and New York daylight-saving semantics.
- Ethan Rosenthal's live Kaggle listing now exposes eleven annual Parquet files, 2016–2026. The six 2021–2026 files total 18,317,454,998 bytes and were omitted locally by the downloader's 2016–2020 defaults, not absent from the source.
- Verify online files without launching the full 18.32 GB transfer: inspect HTTP range responses, valid Parquet trailers/footer schemas, row counts and fetched_at statistics. Record that footer statistics establish extrema, not continuous station-hour completeness or a complete content-integrity scan.
- A 2026 file label does not imply a complete year. Footer statistics end on 2026-09-27; seek later snapshots separately.
- Public alternative: MaxHalford/bike-sharing-history, monthly GCS Parquet exports. Published NYC inventory contains 28 objects: April and August–December 2024, all months in 2025, January–October 2026. Use committed_at_utc as scrape/commit evidence, not identical to the GBFS last_reported time.
- GitHub alternatives: inspect actual _status.json files and their last_updated values, not just repository descriptions or commit dates. Preserve sparse capture patterns and avoid conflating different providers.
- Source checks retain small samples and source metadata under ignored data/external; commit only derived findings and non-sensitive source inventory. No model or target preparation is performed. Kaggle reports CC BY 4.0; other collectors' code licenses do not automatically resolve underlying feed-data terms.
- Final data sufficiency still requires full-file integrity, station-hour coverage, identity/field checks, train/test periods, and declared success criteria. Do not label observations between min/max timestamps as gap-free without checking.

## Next collection action

The existing command `.venv/bin/python download_station_status.py --from 2021 --to 2026` selects the six missing annual files and leaves the existing five in place. This investigation verifies their availability; the full transfer is not started by this source-check task.
