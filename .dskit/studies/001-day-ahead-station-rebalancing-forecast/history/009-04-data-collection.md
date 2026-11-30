<!-- History entry: 009; IBM step: 04; Created: 2026-11-30T12:01:07+00:00; Reason: Record that the owner stopped further archive downloads after the four active NYC files finished; inventory the final files and the remaining unstarted archives. -->

# 04 — Data Collection: Download stop record

Status: Draft. This entry updates the local download state after the owner
asked that already-active archives finish and no other archives start. Source
details and requirements are in entries 007 and 008.

## Collection State

- Source: Citi Bike public S3 trip archive, listed with
  `https://s3.amazonaws.com/tripdata?list-type=2`; object downloads use
  `https://s3.amazonaws.com/tripdata/{filename}`.
- Scope selected: 45 NYC archives spanning 2013-06 to 2026-10, plus the five
  specified Jersey City archives from 2015-09 through 2016-01. Jersey City
  remains separate from the approved NYC station population.
- Final status snapshot is in [`DATA_DOWNLOAD_STATUS.md`](../../../../DATA_DOWNLOAD_STATUS.md),
  timestamped 2026-11-30 14:01 Africa/Cairo: **39 complete, 0 partial, 11 not
  downloaded**. The 11 unstarted archives are 2025-12 and 2026-01 through
  2026-10. No download process is running.
- The four archives active when the owner requested the stop all finished:
  `202508-citibike-tripdata.zip`, `202509-citibike-tripdata.zip`,
  `202510-citibike-tripdata.zip`, and `202511-citibike-tripdata.zip`. No other
  archives were started after the stop request.
- All five historical station-status Parquet files remain present; their
  coverage is 2016-09-18 through 2020-12-31. No post-2020 status archive was
  added.

## Validation and Remaining Work

- The 39 complete trip archives have local byte sizes matching the S3 listing.
  The downloader checks this before marking a file complete. Expanded archives
  have not all been independently checked with `unzip -t` or SHA-256 hashed.
- The first eight NYC trip archives and five station-status files retain their
  fingerprints in `artifacts/manifest.md`. ART-014 tracks the updated status
  report.
- The user-requested stop leaves 11 listed NYC archives uncollected. Do not
  resume them unless the owner asks. The default script command targets the
  full list; use its `--only FILENAME ...` option when resuming a bounded set.
- This download stop does not resolve the missing continuous post-2020
  station-status history, minimum coverage, study periods, or sufficiency.
