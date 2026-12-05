# Handoff — 001-day-ahead-station-rebalancing-forecast

- Updated: 2026-12-05T08:04:30+00:00
- Git base commit: 3995f19e59182982bf5cc4849ff1be971f4b6fbd
- Git branch: main
- Working tree at handoff: dirty
- Current IBM stage: 08 — Evaluation
- Next IBM stage: Business Understanding

## Current state

Whole-project big-data Spark principle updated (2026-12-05) in .dskit/memory/principles.md so Apache Spark is required across full-scale data processing, feature reduction, modeling, and evaluation. Prior standalone runs (EXP-010..031, best Track A EXP-031-trackA 1.34738 MAE, best Track B EXP-025 nb_exact_median 1.26938 MAE) remain preserved as prior evidence; W-025 added as Proposed for migrating full-scale modeling and evaluation to Spark. The 9.67M-row v005 test split remains strictly sealed.

## Decisions and evidence

See the numbered IBM artifacts, experiment records, evidence gates, and artifact manifest.

## Blockers and unknowns

Spark modeling migration (W-025) unstarted under the 2026-12-05 whole-project big-data principle; business thresholds (CHK-001), midnight-as-of / forward-in-time leakage evidence (CHK-003), date-level cluster uncertainty (CHK-005), deployment owner (CHK-007), and feedback plan (CHK-008) remain open; test split stays sealed.

## Open work and checks

- Open work items: 7
- Unpassed evidence gates: 5

## Most recent experiment

EXP-031

## Exact next action

Confirm with the owner whether to migrate the modeling and evaluation pipeline to Apache Spark (W-025, choosing Spark MLlib / xgboost.spark / PySpark TorchDistributor) before evaluating on the sealed v005 test split or v001 forward-in-time split.
