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
