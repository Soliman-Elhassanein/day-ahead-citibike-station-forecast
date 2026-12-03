# Handoff — 001-day-ahead-station-rebalancing-forecast

- Updated: 2026-12-03T08:32:08+00:00
- Git base commit: d2ad5122c7f4940542e6613300748bce3b2181f1
- Git branch: main
- Working tree at handoff: dirty
- Current IBM stage: 06 — Data Preparation
- Next IBM stage: Business Understanding

## Current state

Training version 003 removes the two calendar flags and uses zero-distance holiday and summer fields. It preserves all rows and split assignments from version 002. The Open Bus station-hour Parquet is available separately.

## Decisions and evidence

See the numbered IBM artifacts, experiment records, evidence gates, and artifact manifest.

## Blockers and unknowns

The early trip-source crosswalk is still needed. Repeated Open Bus wall-clock hours have no unique UTC key. The training snapshot is retrospective.

## Open work and checks

- Open work items: 6
- Unpassed evidence gates: 7

## Most recent experiment

EXP-008

## Exact next action

Check dated station identity against early NYC trip endpoints before expanding the feature table. Review the recommended annual-source precedence for verified overlaps.
