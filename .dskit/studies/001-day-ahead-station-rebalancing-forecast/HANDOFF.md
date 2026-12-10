# Handoff — 001-day-ahead-station-rebalancing-forecast

- Updated: 2026-12-10T09:23:11+00:00
- Git base commit: aac8d633575c1648fac76cf37e0c2d82e02b0bfe
- Git branch: main
- Working tree at handoff: dirty
- Current IBM stage: 06 — Data Preparation
- Next IBM stage: Business Understanding

## Current state

Spark runtime benchmarks complete (EXP-043 scalability, EXP-044 shuffle/partition behavior; history/044, reports/spark_bench/, ART-079/ART-080). Export write scales near-linearly with rows; aggregation absorbs row growth via partial aggregation; thread speedup plateaus at 8-16; shuffle-partition setting second-order with AQE coalescing; export shard count crosses the bypass-merge writer threshold at 256 (thought TH-20261210-bf20ce). Pipeline defaults confirmed; no runtime or model setting changed; test split still sealed; Track B shortlisted; Track A unstable.

## Decisions and evidence

See the numbered IBM artifacts, experiment records, evidence gates, and artifact manifest.

## Blockers and unknowns

Track A run-to-run instability; business thresholds (CHK-001); midnight-as-of leakage evidence (CHK-003); deployment owner and feedback plan; GPU shared with another project (runs need about 9 GB free)

## Open work and checks

- Open work items: 7
- Unpassed evidence gates: 4

## Most recent experiment

EXP-044

## Exact next action

W-026: stabilize Track A training on the Spark GPU path, then write a new test pre-registration that adds holiday-date and rush-hour error slices. Optional: reduced-input retraining (TH-20261207-89c497). Owner items still open: CHK-001, CHK-003, CHK-007, CHK-008.
