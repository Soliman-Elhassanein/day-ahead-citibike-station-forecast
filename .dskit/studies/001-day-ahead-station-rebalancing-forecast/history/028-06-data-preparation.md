<!-- History entry: 028; IBM step: 06; Created: 2026-12-03T08:29:48+00:00; Reason: Remove redundant calendar flags from the training dataset -->

# 06 — Data Preparation: Calendar features for training version 003

Version 003 removes `is_holiday` and `is_summer_break`. The existing `days_until_next_holiday` is zero on an observed federal holiday. The new `days_until_next_summer_break` is zero throughout a curated summer break, positive before the next known summer break, and null after the last known break. Summer retains its own calendar feature because the large-break calendar describes other school closures.

The build reuses the NYC station-hour base stages and seed-42 random assignment by New York forecast date from version 002. The station-hour grain, target counts, four-week history, evaluation flags, and retrospective cutoff limits follow history/023. The check procedure is in EXP-008.
