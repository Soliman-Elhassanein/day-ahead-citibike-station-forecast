# Project Log

Human-readable, append-only record of material progress, findings, decisions,
and handoffs across agents and sessions. Use `dskit log` to add entries.


## 2026-11-29T19:36:15+00:00 — study

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Created and activated study: Day-ahead station rebalancing forecast

## 2026-11-29T19:37:11+00:00 — iteration — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Business objective stated by the project owner; drafting the analytic approach with open items marked.

## 2026-11-29T19:37:46+00:00 — decision — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Recorded the owner's objective (day-ahead, 24-hour station inventory forecast and add/remove alerts). Proposed, not approved: forecast arrivals and departures and derive inventory from an observed 00:00 level. Trip files lack inventory and capacity. Next: owner decisions on inventory source, thresholds and data period.

## 2026-11-29T19:37:46+00:00 — handoff — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Study 001 created. Stages 01 and 02 drafted from the owner's objective, with proposals marked as inferred. No new modeling or data preparation. Nothing is committed: no commit was authorised and Git user.name and user.email are unset.

## 2026-11-29T19:43:12+00:00 — finding — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Supersedes the earlier note that no inventory archive was found. Kaggle dataset rosenthal/citi-bike-stations (CC BY 4.0, third-party collection) offers station status 2016-09-18 to 2026-09-27, about 21.6 GB; anonymous partial reads succeeded. Station capacity is present from 2019-08. Publisher reports gaps in mid-2017 and January 2018, and hour-level poll times before 2019-08. Checked: 931 of 936 start stations in 2019 trips match legacy_id (99.98% of trips). Full files not downloaded.

## 2026-11-29T20:10:26+00:00 — finding — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Downloaded station status 2016-2020 (5 files, 3.24 GB). Coverage from 2016-09-18; hours with no snapshot: 2016 3, 2017 2421 (27.6%), 2018 407, 2019 1, 2020 5. Capacity absent before 2019-08; poll times hour-level before 2019-08. Trip start stations found: about 99.97% by legacy_id 2016-2019, 99.05% by name 2020. October 2019 hourly inventory change vs net trip flow correlation 0.619 at zero shift, near zero at 4-5 hour shifts.

## 2026-11-29T20:10:33+00:00 — handoff — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Station status 2016-2020 downloaded, checked and fingerprinted with the trip zips. Stage 01-02 drafts updated. Nothing is committed: no commit authorised and Git identity unset.

## 2026-11-30T04:37:50+00:00 — iteration — 01 — Business Understanding

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner approved a simpler, probability-based framing that replaces the earlier proposals.

## 2026-11-30T04:38:06+00:00 — iteration — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Recording the approved analytic approach for the probability-based framing.

## 2026-11-30T04:38:20+00:00 — decision — Principles and stages 1-2

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner approved: day-ahead probability of shortage and overflow per station and hour, with add or remove action; no priority ranking; excluded truck routes, staffing and same-day updates; principles on pre-midnight information, reproducibility, data handling and coursework-only advice. Not decided: probability cut-off, success criteria, measures, unmet-need definition, model, baselines, data periods, station scope, deadline. Earlier proposals in entries 001-002 are not adopted.

## 2026-11-30T04:38:20+00:00 — handoff — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Approved framing recorded in history 003 and 004 and in principles. Open items are marked TODO. Nothing is committed: no commit authorised and Git identity unset.

## 2026-11-30T04:41:42+00:00 — decision — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner chose outcome definition A: shortage = station has no bikes available; overflow = station has no free docks. Estimating unmet need is not adopted. Next open decision: hourly rule for counting empty or full.

## 2026-11-30T04:41:42+00:00 — handoff — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Outcome definition chosen (empty or full) and recorded in history 003 and 004. Nothing is committed: no commit authorised and Git identity unset.

## 2026-11-30T04:42:36+00:00 — decision — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner chose the hourly rule: an hour counts as shortage (overflow) if any status reading in it shows no bikes (no free docks). August 2019 base rates: 18.7% shortage, 10.3% overflow station-hours. Next open decision: probability cut-off.

## 2026-11-30T04:42:36+00:00 — handoff — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Outcome and hourly rule decided and recorded in history 003 and 004. Nothing is committed: no commit authorised and Git identity unset.

## 2026-11-30T04:43:25+00:00 — decision — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner chose to set the alert probability cut-off later from results on data not used for training, possibly separate for shortage and overflow, fixed before the final test. Next open decision: data periods.

## 2026-11-30T04:43:25+00:00 — handoff — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Outcome definition, hourly rule and cut-off procedure recorded in history 003 and 004. Nothing is committed: no commit authorised and Git identity unset.

## 2026-11-30T05:02:46+00:00 — iteration — 03 — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner asked for step 3; stages 1 and 2 still have open items.

## 2026-11-30T05:03:02+00:00 — progress — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Wrote stage 03 draft from approved decisions and observed data facts; undecided requirements marked TODO.

## 2026-11-30T05:03:02+00:00 — handoff — 03 — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Stage 03 draft written in history 005. Stages 01-03 have open items. Nothing is committed: no commit authorised and Git identity unset.

## 2026-11-30T05:12:03+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner asked for step 4; stages 1 to 3 still have open items.

## 2026-11-30T05:12:24+00:00 — progress — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Wrote stage 04 draft: sources, lineage, counts, integrity checks, coverage against requirements and gaps. Sufficiency decision open.

## 2026-11-30T05:12:24+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Stage 04 draft written in history 006. Stages 01-04 have open items. Nothing is committed: no commit authorised and Git identity unset.

## 2026-11-30T05:27:02+00:00 — finding — Data Understanding

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Created notebooks/station_status.ipynb. No missing or negative bike or dock values; large gaps are system-wide; 982 temporary station IDs on 2020-06-09 are excluded; 1.3-4.0% of station-hours are suspect (zero bikes and docks or not operating); in-service shortage rate 11-18% and overflow 6-9% by year; current_station_id would leak survival information. Stage 05 record not yet written.

## 2026-11-30T05:27:02+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Station status exploration notebook created and run. Stage 05 record not yet written. Nothing is committed: no commit authorised and Git identity unset.

## 2026-11-30T06:15:35+00:00 — progress — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Expanded download_citibike.py to include the five specifically requested Jersey City archives; all five downloaded and size-verified. Resumed the NYC archive collection with four concurrent downloads. Eight NYC archives from 2013–2020 were already complete; newer NYC archives remain in progress in data/raw. Ruff check and format check pass. Raw data remains git-ignored.

## 2026-11-30T06:15:35+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Data Collection is in progress: five requested Jersey City archives downloaded and verified; the remaining NYC archives are downloading four at a time, with partial files resumable. Downloader Ruff checks pass.

## 2026-11-30T09:50:08+00:00 — progress — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Added and registered DATA_DOWNLOAD_STATUS.md (ART-014), a timestamped per-file inventory of all 50 Citi Bike archives and the five station-status files. Snapshot 2026-11-30 11:49 Africa/Cairo: 24 trip archives complete, 4 partial, 22 not yet present; all five station-status Parquet files present. The NYC transfer remains active, so refresh the inventory after completion. Linked the inventory from README.md.

## 2026-11-30T09:50:08+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: A timestamped inventory is recorded in DATA_DOWNLOAD_STATUS.md and registered as ART-014. At snapshot time, 24 of 50 Citi Bike archives were complete, 4 partial and 22 not yet downloaded; all five station-status Parquet files were present. The download remains active.

## 2026-11-30T10:10:44+00:00 — iteration — 03 — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Revise data requirements to document exact source APIs, time and geographic coverage, post-2020 status gaps, and distinguish NYC scope from supplementary Jersey City files.

## 2026-11-30T10:11:53+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Record the actual archive names, API endpoints, current local download state, observed coverage, separate Jersey City files, and verified post-2020 station-status sources after revising requirements.

## 2026-11-30T10:14:48+00:00 — progress — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Created history/007-03-data-requirements.md with the approved station-hour outcomes and input windows, required fields, S3 ListObjectsV2 and Kaggle dataset API endpoints, GBFS discovery/live feed URLs, data-use/attribution terms, time/geography boundaries, and post-2020 station-status gap. Kept Jersey City as separate supplementary data under the already-approved NYC population.

## 2026-11-30T10:14:48+00:00 — progress — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Created history/008-04-data-collection.md with actual source owners, API URLs, selected file coverage, local archive status, lineage, checks, permissions, and sufficiency limits. Web review found the NYC Comptroller's June-July 2023 status capture and a March 2024 sample branch, but no continuous post-2020 station-status archive. Download status snapshot remains 24 complete, 4 partial, 22 missing across 50 Citi Bike files; last process check found no downloader running.

## 2026-11-30T10:14:48+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Revised data requirements (history/007) and collection record (history/008) now document source APIs, exact NYC/JC file scope, existing historical coverage, permissions and the missing continuous post-2020 station-status labels. DATA_DOWNLOAD_STATUS.md records 24 complete, 4 partial, 22 absent trip archives at its timestamp; all five historical station-status files are present. The interrupted trip download is not currently running.

## 2026-11-30T10:16:55+00:00 — progress — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Updated the stage 03 and 04 records with full source/API paths, scope and coverage, data terms, temporal and geographic limits, and the known post-2020 target-label gap. Re-started the interrupted public S3 archive transfer; 50 targets remain, using four parallel downloads and resumable partial files. Snapshot inventory remains timestamped at DATA_DOWNLOAD_STATUS.md.

## 2026-11-30T10:16:55+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Stage 03 and 04 iteration-3 records now document the data fields needed, source APIs and landing pages, file coverage/naming, owner-verified NYC scope, five separate Jersey City files, source terms, and post-2020 station-status limitations. The NYC archive downloader has been restarted and is active with four concurrent resumable downloads.

## 2026-11-30T12:01:07+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Record that the owner stopped further archive downloads after the four active NYC files finished; inventory the final files and the remaining unstarted archives.

## 2026-11-30T12:03:52+00:00 — progress — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: The four archives active when the owner requested the stop finished: 202508, 202509, 202510 and 202511. Refreshed DATA_DOWNLOAD_STATUS.md records 39 complete, 0 partial and 11 unstarted archives; no downloader process is active. Added a bounded --only option to the downloader and recorded that the 11 remaining archives must not be resumed unless requested.

## 2026-11-30T12:03:52+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Four active Citi Bike archives finished at the owner request. Snapshot: 39 complete, 0 partial, 11 unstarted; no downloads active. The 11 remaining archives are intentionally untouched. Data collection records and status inventory updated.

## 2026-11-30T21:02:25+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner asked to continue remaining NYC and Jersey City data. Live S3 listing revealed 133 JC trip archives, while earlier project scope included only five; expand data collection to all listed JC files and add the public March 2024 station-status sample.

## 2026-11-30T21:02:37+00:00 — iteration — 03 — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: The owner asked about remaining NYC and Jersey City data. Live S3 inventory showed 133 JC monthly trip archives, not just the five initially selected. Revise requirements to identify all available NJ archives while keeping the approved analytical population as NYC unless changed.

## 2026-11-30T21:02:37+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Collect the remaining NYC trip files, expand the downloader to the full public JC archive listing, and acquire the available public March 2024 station-status sample.

## 2026-11-30T21:31:29+00:00 — progress — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Completed all 178 trip archives listed in Citi Bike S3: 45 NYC and 133 JC files, every local byte size matching the S3 listing. Expanded download_citibike.py to include all JC-prefixed trip archives and URL-encode names; a source key containing a space downloaded after retry. Added NYCComptroller March 2024 station-status sample locally (1,812,548 rows, 2,212 stations, 820 snapshots), registered ART-015, and regenerated DATA_DOWNLOAD_STATUS.md (ART-014). Ruff 0.16.2 check and format --check passed; the expanded ZIPs have not all been independently tested or fingerprinted. Continuous post-2020 status coverage and sample reuse terms remain unresolved.

## 2026-11-30T21:31:29+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: All 178 trip archives currently listed in S3 are present and size-checked: 45 NYC and 133 JC. Five Kaggle station-status Parquet files (2016–2020) and one March 2024 Comptroller sample are local. No downloads are active; data inventory and collection records are updated.

## 2026-12-01T08:54:10+00:00 — iteration — 03 — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Investigate MacWright station-status archive recovery requested by owner; define recovered sample scope and identity checks.

## 2026-12-01T08:54:43+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Recovered MacWright combined Parquet and companion metadata from July 2023 Wayback captures; document actual coverage and limitations.

## 2026-12-01T08:55:37+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Recovered MacWright combined station Parquet via Wayback: 4,938,973 rows, 1,914 station codes, June 29–July 8 2023 UTC; archived metadata and lookup saved locally and fingerprinted. Trip archive count remains 178. Continuous post-2020 coverage remains incomplete.

## 2026-12-01T09:07:57+00:00 — iteration — 03 — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Broad web, Reddit and GitHub investigation found Kaggle annual station files for 2021–2026; correct prior source-coverage claim using live listing and Parquet footer evidence.

## 2026-12-01T09:08:21+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Record verified Kaggle 2021–2026 footer metadata, Max Halford monthly downloads, and raw GitHub snapshot inventories; distinguish source availability from local downloads.

## 2026-12-01T09:11:39+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Broad source search corrected major error: Kaggle lists station Parquets for 2016–2026; six later files (18.32 GB) omitted by local downloader defaults. Verified all six footer schemas, row counts and fetched_at ranges: calendar years 2021–2025, Jan 1–Sep 27 2026. Max Halford provides working monthly archive through Oct 2026; three samples read. Multiple GitHub raw archives extend into Nov 2026, with gaps. Updated README, inventory, requirements, collection evidence and source report; no full annual transfer started.

## 2026-12-01T09:13:58+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner requested download of six missing Kaggle station-history files (2021–2026); resumable background transfer started.

## 2026-12-01T09:13:58+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner-requested 2021–2026 Kaggle annual station downloads are running in user service citibike-station-status-download.service, four files concurrently, 18.32 GB total. Partials retained and resumable; downloader verifies final size and Parquet markers. Full transfer completion is not yet claimed.

## 2026-12-01T13:18:34+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Six owner-requested Kaggle station archives for 2021–2026 finished successfully; verify files and record completion.

## 2026-12-01T13:19:13+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: All six requested Kaggle station archives 2021–2026 downloaded: 18,317,454,998 bytes. All eleven annual files 2016–2026 are now local. New files match expected sizes and PAR1 markers, have readable metadata/expected row counts and full-file SHA-256 fingerprints (ART-024–ART-029). Download service exited successfully; README and inventory updated.

## 2026-12-01T13:19:44+00:00 — iteration — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner decided to treat the study as a large-data project using Apache Spark; record the processing constraint in the analytic approach.

## 2026-12-01T13:20:25+00:00 — decision — Principles

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner decided on 2026-12-01 to treat the study as a large-data project using Apache Spark. Recorded Spark as the full-scale processing engine, bounded driver extracts and reproducible runtime requirements. PySpark is the planned Python interface; setup, resources and model selection remain open.

## 2026-12-01T13:20:25+00:00 — handoff — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner selected Apache Spark for this large-data project. Principles, README and analytic approach entry 019 record Spark ingestion, quality checks, joins, hourly aggregation and feature preparation. PySpark planned; no dependencies installed, notebooks migrated or models selected. All eleven Kaggle annual station files and 178 trip archives remain local.

## 2026-12-01T14:44:13+00:00 — iteration — 05 — Data Understanding

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner requested a fresh exploration of all downloaded trip and station data using Spark; build reproducible full-data diagnostics and updated notebooks.

## 2026-12-01T15:19:19+00:00 — progress — Data Understanding

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-001 running: pinned local Spark/Java installed; reusable all-source profiling modules and rebuilt notebooks written; eight boundary tests and Ruff checks pass. Full scans are active. Initial NTFS shuffle bottleneck was resolved by native Linux scratch; narrow distinct-poll aggregation preserves outcome rules. Explicit UTC serialization fixes host display offsets. Final counts, report packaging and clean-kernel notebook execution remain pending.

## 2026-12-01T15:21:27+00:00 — iteration — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Spark exploration materializes schema-normalized trip rows and observed station-hour tables; document these reversible exploration derivations and their limits.

## 2026-12-01T18:04:31+00:00 — progress — Data Understanding and Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-001 completed with Spark 4.3.0: all 178 trip archives and eleven station files scanned; 340909461 trip rows and 3900245113 station records; 129925403 canonical observed station-hours. Counts reconcile to independent station footers and retained source-reading totals. Both notebooks executed cleanly; six figures reviewed/exported; nine boundary tests and Ruff check/format passed. ART-030–ART-033 register prepared snapshot, aggregate fingerprints and notebooks. Geography/identity, source terms, measurement rules, splits and success criteria remain open. GPU and feature candidates recorded as proposals, not implemented.

## 2026-12-01T18:04:31+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Completed expanded-data Spark exploration EXP-001. Pinned local Spark/Java runtime and reusable pipeline; all trip/station sources scanned, 3.900B station records and 340.909M trip source rows, 129.925M canonical station-hours. Both notebooks executed; six figures and aggregate report under reports/spark_eda. Nine boundary tests, Ruff and full-data reconciliation/fingerprints passed. Stage 05–06 evidence and ART-030–ART-033 current.

## 2026-12-02T13:05:11+00:00 — progress — Data Understanding

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-002 completed. Spark found 76 strict candidate intervals in a July 2025 week. Fresh notebook kernel, ten tests, Ruff and candidate reconciliation passed. Operator logs remain unavailable in the public sources searched.

## 2026-12-02T13:05:11+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-001 full Spark exploration and EXP-002 rebalancing pilot complete. Pilot found 70 candidate additions and six removals in July 14 to 20, 2025. Direct staff attribution needs event logs. See notebooks/rebalancing.ipynb.

## 2026-12-02T14:13:04+00:00 — progress — Data Understanding

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-003 completed. Spark scanned all eligible station years, applied independent early bicycle-ID trajectory checks and reviewed five supplements. 55,020 strict candidate rows reconcile, and all 76 pilot rows reproduced. Eight July operator reports provide systemwide comparisons. Eleven tests, Ruff and fresh-kernel notebook execution passed. No forecasting target or feature change was adopted.

## 2026-12-02T14:13:04+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-003 completed archive-wide rebalancing review. 55,020 strict short-window candidates and separate legacy and supplemental evidence. All candidate rows checked independently and all 76 pilot examples reproduced. Updated rebalancing notebook includes exact candidate windows, exposure and official July totals.

## 2026-12-02T14:48:34+00:00 — iteration — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner specified station-ID-free hourly departure and arrival count forecasts, holiday and break distances, and four-week same-slot trip statistics.

## 2026-12-02T14:48:56+00:00 — handoff — 02 — Analytic Approach

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Stage 2 now records the owner’s hourly departure and arrival targets, no station ID as an input, calendar distances, and four-week trip statistics. Observed empty and full remain evaluation fields.

## 2026-12-02T19:39:33+00:00 — iteration — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Validate the station-hour join for the revised departure and arrival dataset

## 2026-12-02T19:40:58+00:00 — progress — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-004 reconciled mapped departures and arrivals, counted unmatched endpoints, and verified the four-week same-slot join preserves target keys. Ruff lint and format and 11 unit tests passed.

## 2026-12-02T19:40:58+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-004 completed the development join audit and registered official calendar sources. The final NYC-only dataset and split manifest are pending.

## 2026-12-02T19:53:26+00:00 — progress — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-005 published 65,600,025 unique station-hours in three verified Parquet splits. DuckDB checked saved totals, daylight saving and cross-split history. Thirteen tests and Ruff lint and format passed.

## 2026-12-02T19:53:26+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Version 001 of the retrospective Citi Bike station-hour dataset is published and verified. It contains 65,600,025 rows across train, validation and test.

## 2026-12-02T19:57:05+00:00 — progress — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-006 wrote the seeded random-date Parquet allocation and verified date isolation and row contents.

## 2026-12-02T19:57:05+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Version 002 assigns existing station-hour rows to seeded random-date splits across all four available dataset years.

## 2026-12-02T20:41:11+00:00 — iteration — 03 — Data Requirements

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Record requirements for the authorized Open Bus early station archive

## 2026-12-02T20:41:21+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Download and verify published Open Bus station snapshot files

## 2026-12-02T21:08:08+00:00 — progress — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Downloaded and independently verified 45 files and 2,738,319,636 bytes for the Open Bus archive. December 2015 has only two dates.

## 2026-12-02T21:08:08+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: The Open Bus station snapshot download is complete and verified. Version 002 remains the latest prepared dataset.

## 2026-12-02T21:21:38+00:00 — iteration — 05 — Data Understanding

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Validate the Open Bus source clock and station-hour coverage

## 2026-12-02T21:22:05+00:00 — iteration — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Materialize the audited Open Bus station-hour observations

## 2026-12-02T21:23:07+00:00 — progress — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-007 generated 14,911,351 unique observed Open Bus station-hours. Spark and DuckDB totals reconcile. Fourteen tests and Ruff checks passed.

## 2026-12-02T21:23:07+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: The Open Bus station-hour Parquet is built and verified. It contains 14,911,351 observed rows and 5,043,501 pre-September-2016 rows.

## 2026-12-03T08:29:48+00:00 — iteration — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Remove redundant calendar flags from the training dataset

## 2026-12-03T08:32:08+00:00 — progress — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-008 verified the v003 calendar revision across all 65,600,025 rows. All 14 tests and the configured Ruff lint and format checks passed.

## 2026-12-03T08:32:08+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Training version 003 removes the two calendar flags and uses zero-distance holiday and summer fields. It preserves all rows and split assignments from version 002. The Open Bus station-hour Parquet is available separately.

## 2026-12-03T09:27:11+00:00 — iteration — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Remove the date and UTC timestamps from the training export

## 2026-12-03T09:28:25+00:00 — progress — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-009 verified 65,600,025 rows in v004. All 14 tests and the configured Ruff lint and format checks passed.

## 2026-12-03T09:28:25+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Training export v004 omits the date and both UTC timestamps from its rows and preserves the v003 split assignments. Version 003 carries the station-hour keys.

## 2026-12-03T09:44:14+00:00 — iteration — 07 — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Plan the six representations and three predictors for hourly trip counts

## 2026-12-03T10:01:23+00:00 — iteration — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Record the completed validation grid and compare it with the history benchmark

## 2026-12-03T10:01:24+00:00 — progress — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-010 completed 18 runs. Best fitted validation MAE was 1.3596 versus 1.3492 for the history benchmark. Ruff, 14 tests, split and sample checks passed.

## 2026-12-03T10:01:24+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Completed the v004 retrospective validation grid. The four-week history benchmark led overall MAE. Uncompressed XGBoost and the neural network were the top two fitted candidates.

## 2026-12-03T10:51:47+00:00 — iteration — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Export only station-hours with both observed trip targets

## 2026-12-03T10:52:44+00:00 — progress — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Verified 63,787,869 rows with both known trip targets in v005. All 14 tests and the configured Ruff checks passed.

## 2026-12-03T10:52:44+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Version 005 contains 63,787,869 rows with both observed trip targets, including 44,618,527 training rows. The v004 validation grid remains the first modeled comparison.

## 2026-12-03T10:55:38+00:00 — iteration — 07 — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Train the two shortlisted models on the complete eligible v005 training split

## 2026-12-03T10:58:24+00:00 — iteration — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Compare the full-data fits with the history benchmark on all validation rows

## 2026-12-03T10:58:24+00:00 — progress — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-012 fit the two shortlisted models on 44,618,527 rows. XGBoost scored 1.35515 versus the 1.35886 history benchmark on full validation. All tests and configured Ruff checks passed.

## 2026-12-03T10:58:24+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: The full v005 training run is complete. XGBoost narrowly led the history benchmark on all validation rows. Both fitted models were saved and reloaded.

## 2026-12-03T11:02:42+00:00 — iteration — 07 — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Compare a three-layer count network with the original architecture

## 2026-12-03T11:04:43+00:00 — iteration — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Compare both neural architectures on full validation

## 2026-12-03T11:04:43+00:00 — progress — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-013 fit three 64-neuron hidden layers on all 44,618,527 train rows. Validation MAE was 1.38728. All 14 tests and configured Ruff checks passed.

## 2026-12-03T11:04:43+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: The full v005 three-layer network scored 1.38728 validation MAE. The original 64–32 network scored 1.38104 and the four-week benchmark scored 1.35886. No test scoring was performed.

## 2026-12-03T11:22:27+00:00 — iteration — 07 — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Fill the remaining full-data representation and model combinations

## 2026-12-03T11:24:22+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-014 initial L-BFGS attempt on all uncompressed features emitted invalid-matmul warnings and stopped after one iteration per target. Discarded the results and restarted with Newton-Cholesky for the same penalized Poisson objective.

## 2026-12-03T11:33:58+00:00 — iteration — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Compare the completed full-data grid under the fixed validation measure

## 2026-12-03T11:36:19+00:00 — progress — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Completed the 24-cell full-data grid. Unreduced XGBoost scored 1.35515. SAE with the 64–32 network led the reduced runs at 1.36025. Full-data Poisson gradient and checkpoint audits passed.

## 2026-12-03T11:36:19+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: The 24 full-data validation combinations are complete. XGBoost with all features led overall, and SAE with the 64–32 network led the reduced runs. The test split remains sealed.

## 2026-12-04T09:02:00+00:00 — iteration — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Retire standalone Poisson regression and use the four-week history reference

## 2026-12-04T09:02:27+00:00 — progress — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Retired standalone Poisson regression from the active grids. The four-week history baseline now appears in every report with model-minus-baseline MAE. Verified all training entry points and all 14 tests.

## 2026-12-04T09:02:27+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: The active comparisons use XGBoost and the two neural architectures against the four-week historical average. Standalone Poisson regression is retired. The full test split remains sealed.

## 2026-12-04T17:50:13+00:00 — iteration — 07 — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Investigate neural network underperformance and test optimization, feature, architecture, and loss improvements

## 2026-12-04T18:30:28+00:00 — iteration — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Evaluate neural network investigation experiments EXP-018 through EXP-031 against four-week baseline and XGBoost

## 2026-12-04T18:32:25+00:00 — progress — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Completed NN investigation (EXP-018..031 across 4 exp/nn-* branches) on v005 with test split sealed. Track A 3-seed Poisson DCN-ResNet ensemble reached 1.34738 MAE (-0.01149 vs 4w baseline, -0.00777 vs XGBoost), 2.58295 RMSE, +0.00006 bias; Joint 8-dim SAE reached 1.34812 MAE; Track B NB exact median hit 1.26938 MAE and 3-seed direct L1 hit 1.27693 MAE. Ruff lint/format and all 25 unit tests passed.

## 2026-12-04T18:32:25+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Neural network investigation (EXP-018..031 across 4 preserved exp/nn-* branches, merged into main at 72d5742) beat both the four-week average (1.35886 MAE) and XGBoost (1.35515 MAE). Best Track A mean-calibrated model: 3-seed 5-flag DCN-ResNet Poisson ensemble (EXP-031-trackA: 1.34738 MAE, 2.58295 RMSE, +0.00006 bias); best single-seed Track A: Joint 8-dim SAE Poisson (EXP-029: 1.34812 MAE, 2.58647 RMSE); best Track B MAE: Negative Binomial exact median (EXP-025: 1.26938 MAE) and 3-seed direct L1 (EXP-031-l1: 1.27693 MAE). The 9.67M-row v005 test split remains strictly sealed.

## 2026-12-05T08:04:30+00:00 — decision — Principles

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner expanded the 2026-12-01 Spark rule on 2026-12-05: treat the entire project as a big-data project requiring Apache Spark end to end across full-scale data processing, feature reduction, modeling, and evaluation. Prior standalone local Python runs (EXP-010–EXP-031) remain preserved as prior evidence; added proposed work item W-025 for Spark modeling migration.

## 2026-12-05T08:04:30+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Whole-project big-data Spark principle updated (2026-12-05) in .dskit/memory/principles.md so Apache Spark is required across full-scale data processing, feature reduction, modeling, and evaluation. Prior standalone runs (EXP-010..031, best Track A EXP-031-trackA 1.34738 MAE, best Track B EXP-025 nb_exact_median 1.26938 MAE) remain preserved as prior evidence; W-025 added as Proposed for migrating full-scale modeling and evaluation to Spark. The 9.67M-row v005 test split remains strictly sealed.

## 2026-12-05T09:44:21+00:00 — iteration — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Evaluate the Spark pipeline with GPU training (EXP-032..036), date-clustered uncertainty, and the test-unseal decision

## 2026-12-05T09:44:44+00:00 — decision — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Owner delegated decisions; GPU training is the priority. Spark pipeline built: Spark prep (v006), TorchDistributor GPU NN training, xgboost.spark GPU, Spark GPU scoring (EXP-032..035). Spark MLlib rejected as CPU-only. CHK-005 passed: only median forecasts beat four-week with a 204-date CI below 0. Track A did not reproduce (1.35217), so the pre-registered test unseal (EXP-036) is blocked; W-026 opened.

## 2026-12-05T09:45:17+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Spark pipeline with GPU training is in place (src/citibike_spark/spark_gpu.py): Spark builds v006 and train statistics, TorchDistributor trains the networks on the RTX 5070 Ti, xgboost.spark trains on cuda, and Spark predict_batch_udf scores on the GPU (EXP-032..035). Validation: NB median 1.26967 MAE (clearly beats four-week, 204-date CI of the gap [-0.109, -0.071]); Spark Track A ensemble 1.35217 did not reproduce 1.34738; no mean model beats four-week with a CI below 0. CHK-005 passed. Test stays sealed: the pre-registered Track A unseal condition failed (EXP-036 blocked).

## 2026-12-06T19:34:30+00:00 — progress

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-037 feature importance on v006 validation (Spark permutation over 9.49M rows, GPU scoring; XGBoost gain and TreeSHAP in Spark). Four-week history dominates (+1.93 to +2.08 MAE when permuted); calendar inputs together +0.07 to +0.10, led by hour of day. Test split not read.

## 2026-12-06T19:34:35+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-037 feature importance done on v006 validation: four-week history dominates every shortlisted model; calendar inputs worth 0.07-0.10 MAE, led by hour. Spark pipeline state unchanged: Track B NB median shortlisted, Track A unstable, test sealed.

## 2026-12-06T23:58:55+00:00 — iteration — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Evaluate feature importance of the Spark-trained models across six methods (EXP-037..042)

## 2026-12-07T00:00:09+00:00 — progress

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: EXP-038..042 feature-importance study on v006 validation (conditional permutation, drop-group retraining with 20 NB networks and 20 XGBoost boosters on the GPU via Spark, ALE and TreeSHAP interactions, SAGE, regime and cross-model stability). History dominates by every method; hour is the only calendar input with clear unique value; other calendar inputs are largely redundant on average but matter on holidays. Test split not read.

## 2026-12-07T00:00:21+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Feature-importance study complete (EXP-037..042, history/043): six literature methods on v006 validation, Spark + GPU. Four-week history dominates by every method; hour is the only calendar input with clear unique value; remaining calendar inputs are largely redundant on average (all 13 worth 0.017-0.025 MAE after retraining) but matter on holidays (+0.35). is_weekend, days_since_previous_* and Track B variances can be dropped without measurable loss. Test split still sealed; Track B shortlisted; Track A unstable.

## 2026-12-07T05:57:19+00:00 — progress

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Documentation audit: README rewritten in pipeline order with current status, dataset-version table, Open Bus and rebalancing commands, and corrected paths for the older standalone runs (which also predate the Poisson retirement). Added indexes for reports/modeling and reports/modeling/feature_importance; corrected EXP-040 shape descriptions and EXP-037 log note; CHK-005/006 evidence now cites EXP-032..042 and history 042/043; figures and methods survey registered (ART-073..078).

## 2026-12-07T05:57:19+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Feature-importance study complete (EXP-037..042, history/043) and documentation audited (README, report indexes, records). Four-week history dominates by every method; hour is the only calendar input with clear unique value; other calendar inputs matter little on average but a lot on holidays. Test split still sealed; Track B shortlisted; Track A unstable.

## 2026-12-10T08:23:36+00:00 — iteration — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Benchmark Spark scalability, parallelism and shuffle-partition behavior on v006 train samples; validates the big-data runtime and tunes pipeline settings (owner-requested, extends W-011)

## 2026-12-10T09:23:03+00:00 — progress — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Spark runtime benchmarks complete (EXP-043, EXP-044; history/044). New spark_bench harness (src/citibike_spark/spark_bench.py) benchmarks pipeline-shaped jobs on k of the 64 hash-shuffled v006 train shards with event-log stage evidence; runtime.session gained a configs parameter. Results: export write scales near-linearly (slope 0.74; 16.7s at 44.6M rows, 4.56GB shuffle), aggregation absorbs rows via partial aggregation (slope 0.37), scans overhead-bound; threads plateau at 8-16 (efficiency 0.2-0.4); shuffle.partitions flat 12-96 with AQE coalescing 192->25; export shard n=128 slow, n=256 ~3x faster than default 64 (bypass-merge writer threshold). No spill anywhere; full-split row check passed. Reports ART-079/ART-080; thought TH-20261210-bf20ce parked the export-layout change. Ruff check+format pass; 8 new tests; full suite 51 tests OK. Machine-shared caveat noted in records; two full reruns agreed within ~5%.

## 2026-12-10T09:23:11+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Spark runtime benchmarks complete (EXP-043 scalability, EXP-044 shuffle/partition behavior; history/044, reports/spark_bench/, ART-079/ART-080). Export write scales near-linearly with rows; aggregation absorbs row growth via partial aggregation; thread speedup plateaus at 8-16; shuffle-partition setting second-order with AQE coalescing; export shard count crosses the bypass-merge writer threshold at 256 (thought TH-20261210-bf20ce). Pipeline defaults confirmed; no runtime or model setting changed; test split still sealed; Track B shortlisted; Track A unstable.

## 2026-12-10T09:31:14+00:00 — progress — 06 — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Added course-discussion guides: docs/big-data-discussion.md (big-data framing, data volumes, code map, design decisions, EXP-043/044 evidence and show order, expected questions) and docs/ml-discussion.md (problem framing, 17 inputs, model journey, champion numbers with CI, feature-importance story, sealed-test discipline, limitations, expected questions). Documentation only; no code, data or methodology state changed. README layout table links both.

## 2026-12-13T17:51:11+00:00 — progress — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Added notebooks/preview.ipynb: prints 10 rows of the raw trip archive (2026-09 monthly zip) and 10 rows of the v006 train split Parquet, side by side, to show the original-vs-training data contrast. Executed end-to-end (nbconvert), 10-row bounded reads only, no full scans; Ruff check and format both pass. Presentation aid only; no pipeline, dataset, or model change.

## 2026-12-13T17:57:43+00:00 — progress — Data Preparation

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Extended notebooks/preview.ipynb with a station-hour microscope section: station W 20 St & 5 Ave, 2025-07-16 12:00-12:59 NY. Shows every raw ride touching the station (14 departures, 16 arrivals), the live availability readings (0 free docks seen -> was_full=True), and the exact v006 training row, with an assertion that raw ride counts equal the training-row targets. Requested date 2025-07-18 is in the sealed test split, so the nearest train-split date was used and the sealed split was not read. Notebook re-executed end-to-end; Ruff check and format pass.

## 2026-12-13T19:17:29+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Added notebooks/ml_presentation.ipynb for the course ML presentation: dataset/preprocessing recap, feature-engineering visualizations (hour-of-day profile, four-week-mean vs actual hexbins), a live bounded-sample training demo on the GPU (four-week baseline, XGBoost Poisson xgboost.train, Track B DCN-ResNet NB via the project train_checkpoint, exact-median decode), the recorded full-scale validation results with 95% date-clustered intervals, the paired per-date gap bootstrap (-0.0861, CI [-0.1055, -0.0694]), MAE by hour, and Track B permutation importance from EXP-037. Demo evaluated on rows with four-week history (~99.3%); sealed test split untouched. Executed end-to-end; Ruff check and format pass.

## 2026-12-13T21:16:00+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Added visualizations/trackb-architecture.html: a self-contained HTML explainer of the Track B champion architecture (two date-safe towers, residual anchor, DCN-v2 cross network, negative-binomial head, exact-median decoding), with the five design decisions and their EXP evidence, the mean-vs-median decode comparison, training recipe, and results tables. Presentation aid only; HTML validated balanced; no pipeline, dataset, or model change.

## 2026-12-13T21:49:23+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Fixed visualizations/trackb-architecture.html: the numeric-cell class collided with the decision-card badge class, rendering black discs over the numbers in sections 4 and 5. Renamed the badge class; table values now visible. Cosmetic fix only.

## 2026-12-14T09:16:49+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Exported notebooks/ml_presentation.ipynb to notebooks/ml_presentation.pdf (12 A4 pages) via nbconvert HTML + WeasyPrint, all 7 figures embedded. Presentation artifact; no pipeline, dataset, or model change.

## 2026-12-14T12:16:10+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Added visualizations/presentation.html: a 16-slide self-contained HTML deck for the course ML presentation (keyboard/click navigation, embedded real figures from the executed notebook, print CSS exports one slide per page). Also exported visualizations/presentation.pdf (16 landscape pages). Slides: problem, data, preprocessing, feature signal (2 figures), model journey, live demo, full-scale results, paired-gap evidence, MAE by hour, Track B architecture and median decoding, permutation importance, honest limits, big-data angle, one-sentence closer. Verified via WeasyPrint print render: 16 pages, no overflow; HTML balanced.

## 2026-12-14T12:39:04+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Removed Track A mentions from the presentation-facing materials at the owner's request: notebooks/ml_presentation.ipynb (full-scale results now show baseline, XGBoost, Track B; honest-limits bullet dropped; sealed-test wording kept without naming Track A; notebook re-executed, its PDF re-exported), visualizations/trackb-architecture.html (comparison table row removed), visualizations/presentation.html and .pdf (results table row, journey rows reworded, honest-limits card removed, full-scale figure re-embedded from the re-run notebook; deck re-printed, still 16 pages, zero Track A mentions verified). The .dskit experiment records and registry still name Track A because they are the permanent study record of EXP-034/036; docs/ml-discussion.md untouched.

## 2026-12-14T12:59:12+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Renamed the champion in the presentation materials at the owner's request: 'Track B' is now 'the champion' / 'NB network' in notebooks/ml_presentation.ipynb (labels, figure titles, variable names; the recorded candidate key is looked up dynamically instead of appearing as a literal), its PDF export, the slide deck (HTML + PDF, with all four re-titled figures re-embedded), and the architecture page, renamed trackb-architecture.html -> model-architecture.html with its title updated. Also repaired damage from the previous Track A edit: a matching bug had overwritten the notebook's intro cell with a duplicate of the honest-limits cell; the intro was restored from commit 6f875b1 and the notebook re-executed cleanly (demo numbers unchanged: 1.3484/1.3496/1.3509/1.2703). Verified zero Track B mentions across all five presentation files.

## 2026-12-14T12:59:58+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Simplified the slide deck to 15 slides with bigger type and shorter text, and added a new slide using the station-hour microscope figure from notebooks/preview.ipynb (W 20 St & 5 Ave: 14 departures, 16 arrivals, was_full) showing how one hour of trips becomes one training row. Model journey condensed to a four-row results table; per-hour slide dropped in favor of the paired-gap slide; champion and NB network naming kept, no Track A/Track B anywhere. Deck re-printed to presentation.pdf (15 pages, one slide per page, no overflow, verified via WeasyPrint render).

## 2026-12-14T13:06:23+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Expanded the winning-model section of the deck from one slide to three (now 17 slides total): 1 shape (station vs calendar streams, zero-initialized heads, ~109K params), 2 making a forecast (anchor, correction, negative-binomial distribution, median read-off), 3 why the median wins (MAE is minimized by the median; same network 1.3523 mean vs 1.2697 median; the decoding choice accounts for 0.083 of the 0.089 total improvement). presentation.pdf re-exported; 17 pages, one slide per page, verified; no banned names.

## 2026-12-14T13:16:14+00:00 — progress — Modeling

- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Note: Added two XGBoost slides to the deck after the 'What we tried' table (deck now 19 slides): the setup (gradient-boosted trees, Poisson objective, GPU histogram trees via Spark, same 17 inputs, role as the classical bar) and the results (1.3542 full scale and 1.3496 live demo vs the baseline 1.3589/1.3484, gap inside retraining noise ~0.006, verdict: strong but not clearly better than the baseline). Second slide trimmed after the first render overflowed; verified 19 pages, one slide per page, no banned names. presentation.pdf re-exported.

## 2026-12-16T10:42:07+00:00 — study

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Created and activated study: spark-mllib-partition-experiment

## 2026-12-16T10:42:19+00:00 — iteration — 02 — Analytic Approach

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Business understanding recorded from the assignment PDF and owner decisions; translating into the analytic approach for the partition experiment.

## 2026-12-16T10:42:43+00:00 — iteration — 03 — Data Requirements

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Stages 1-2 complete; specifying data requirements for the partition experiment.

## 2026-12-16T10:42:43+00:00 — iteration — 04 — Data Collection

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Data requirements being specified directly against the already-prepared station-hour dataset; collection is a one-time seeded subsample from the registered v005/v006 snapshot.

## 2026-12-16T11:02:11+00:00 — progress

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Created study 002 for the Spark MLlib partition assignment: stages 1-4 complete. Business understanding and analytic approach recorded from the assignment PDF; data requirements set against the prepared v006 dataset; EXP-001 drew the one-time subsample (seed 42, fraction 0.037): 2,000,404 rows of 54,113,133 pooled train+validation rows, zero nulls, fingerprinted as ART-001/ART-002. New module src/citibike_spark/mllib_partition.py (subsample + prepare subcommands; Ruff clean). v006 test split never read; study 001's sealed test stays sealed.

## 2026-12-16T11:02:11+00:00 — handoff — 04 — Data Collection

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Stages 1-4 complete for study 002 (Spark MLlib partition coursework): business understanding, analytic approach, data requirements, and collection (EXP-001 subsample: 2,000,404 rows, seed 42, zero nulls, ART-001/ART-002). Subsample drawn once from pooled v006 train+validation; study 001's test split untouched. Label: high-demand flag at the train-set 90th-percentile departures threshold; classifiers: LogisticRegressionWithLBFGS + DecisionTree.trainClassifier; layouts: baseline + {1, 8, 16, 17} on local[8].

## 2026-12-16T11:02:22+00:00 — iteration — 05 — Data Understanding

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Collection complete (EXP-001 subsample verified); verifying subsample quality, class balance, and mllib API availability.

## 2026-12-16T11:03:51+00:00 — iteration — 06 — Data Preparation

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Data understanding complete: zero duplicates, usable 9.4% class balance at threshold 7, NaN pattern quantified, mllib API verified; preparing label, imputation, and the one-time split.

## 2026-12-16T11:05:57+00:00 — progress

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Study 002 stages 5-6 complete. Stage 5 (reports/mllib_partition/data_understanding.json): zero duplicate keys, usable class balance (whole-sample p90 threshold 7.0, 9.36% positives), NaN quantified (20,906 / 13,417 / 30,391 rows in the five NaN-bearing columns), mllib RDD API verified working under Spark 4.3.0. Stage 6: one-time randomSplit(seed 42, 0.8/0.2) frozen to Parquet; label = departures > train-p90 (7.0); NaN imputed with train-set observed medians applied unchanged to test; verification check passed (rows complete, zero split overlap, zero NaN after preparation, train 9.34% / test 9.42% positives). ART-003/004/005 registered. Fixed two bugs found by the run: duplicated target_hour_ny column list, and Row.count resolving to the tuple method.

## 2026-12-16T11:05:57+00:00 — handoff — 06 — Data Preparation

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Stages 1-6 complete for study 002: subsample (2,000,404 rows, ART-001) verified and understood; frozen one-time split written with label (train-p90 threshold 7.0) and train-fit NaN imputation (medians 99.0 / 0.75 / 0.667). Splits: train 1,600,876 rows (9.34% positive), test 399,528 (9.42%); complete, disjoint, NaN-free (ART-003/004/005). Next: implement both mllib classifiers with fixed settings and the timing harness.

## 2026-12-16T11:06:20+00:00 — iteration — 07 — Modeling

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Preparation complete with frozen splits (ART-003/004/005); planning the mllib modeling and timing experiment before running it.

## 2026-12-16T11:17:34+00:00 — iteration — 08 — Evaluation

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: EXP-002 completed: 30 timed cells, no failures; evaluating against the predeclared acceptance rules before assembling deliverables.

## 2026-12-16T11:18:00+00:00 — progress

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Study 002 stages 7-8 complete. EXP-002 ran the full partition sweep: 30/30 timed cells (2 models x baseline + {1,8,16,17} x 3 reps) on local[8] with event-log evidence. Findings: 1-partition training is 2.7-3.6x slower (25 tasks vs 232 at baseline); 8 vs 16 vs 17 partitions within spread, no speedup from finer partitioning; unchanged baseline fastest by combined time only because its prep avoids the ~206.5MB repartition shuffle; LR metrics identical across layouts, tree balanced accuracy 0.794-0.807 (explained by per-partition binning). Raw table ART-007, summary ART-008, three required plots ART-009/010/011. Warm-up fixes before timing: event dir pre-created, setThreshold used, categoricalFeaturesInfo corrected for 1-based encodings.

## 2026-12-16T11:18:00+00:00 — handoff — 08 — Evaluation

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Stages 1-8 complete for study 002. Sweep (EXP-002) evaluated against predeclared rules: single-partition slowdown real (LR 5.61s vs 2.02s train), no consistent winner among 8/16/17, baseline wins combined time via free prep; predictive stability holds (LR identical, tree 0.794-0.807 BA). All raw rows, summary, and required plots registered (ART-006..011).

## 2026-12-16T11:18:16+00:00 — iteration — 09 — Deployment

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Evaluation passed all predeclared rules; assembling the coursework deliverables (notebook, then presentation).

## 2026-12-16T11:22:07+00:00 — iteration — 10 — Feedback

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Deliverables assembled (notebook ART-012, deck); defining the feedback plan for the coursework submission.

## 2026-12-16T11:22:17+00:00 — progress

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Study 002 stages 9-10 complete. Deliverables assembled: notebooks/spark_mllib_partition.ipynb (ART-012, executed end-to-end via nbconvert, 14 cells, no errors, in the assignment's required section order) and visualizations/spark-mllib-presentation.html + .pdf (ART-013/014, 11 slides, one per page verified via WeasyPrint render; two overflow slides trimmed until the page count matched the slide count). Stage 10 feedback plan recorded (instructor grade + Week-15 Q&A). All eight evidence gates now pass. Remaining owner items: submission channel, presentation slot, contribution statement if presenting as a pair.

## 2026-12-16T11:22:17+00:00 — handoff — 10 — Feedback

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Study 002 complete through stage 10: assignment deliverables ready - executed notebook (ART-012) and 11-slide deck (ART-013/014). All evidence gates passed (CHK-001..008). Results: 1-partition training 2.7-3.6x slower, no speedup among 8/16/17, baseline fastest via free prep, predictive metrics stable.

## 2026-12-16T11:35:56+00:00 — progress

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Updated the study 002 deck at the owner's request to show the numbers explicitly for presenting: new slide 'All results' (full medians table for both models across all five layouts: prep/train/eval/combined seconds plus accuracy, balanced accuracy and recall-1) and new slide 'The four questions, answered with numbers' (one card per assignment question with its concrete numbers). Deck now 13 slides; PDF re-printed, 13 pages, one slide per page, verified.

## 2026-12-16T11:35:56+00:00 — handoff — 10 — Feedback

- Study: `.dskit/studies/002-spark-mllib-partition-experiment`
- Note: Study 002 complete; deck updated per owner request to display all numbers for presenting: full results table slide and per-question numbers slide added (13 slides, ART-015/016).
