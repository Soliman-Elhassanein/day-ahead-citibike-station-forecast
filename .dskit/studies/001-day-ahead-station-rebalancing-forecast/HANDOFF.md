# Handoff — 001-day-ahead-station-rebalancing-forecast

- Updated: 2026-12-03T09:28:25+00:00
- Git base commit: 86269372cf554b2b8e70492132ecb1b71c9ee18f
- Git branch: main
- Working tree at handoff: dirty
- Current IBM stage: 06 — Data Preparation
- Next IBM stage: Business Understanding

## Current state

Training export v004 omits the date and both UTC timestamps from its rows and preserves the v003 split assignments. Version 003 carries the station-hour keys.

## Decisions and evidence

See the numbered IBM artifacts, experiment records, evidence gates, and artifact manifest.

## Blockers and unknowns

The early trip-source crosswalk is still needed. Repeated Open Bus wall-clock hours have no unique UTC key. The training snapshot is retrospective.

## Open work and checks

- Open work items: 6
- Unpassed evidence gates: 7

## Most recent experiment

EXP-009

## Exact next action

Check dated station identity against early NYC trip endpoints before expanding the feature table. Review the recommended annual-source precedence for verified overlaps.
