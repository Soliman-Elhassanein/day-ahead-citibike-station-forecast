# Handoff — 001-day-ahead-station-rebalancing-forecast

- Updated: 2026-12-04T18:32:25+00:00
- Git base commit: 72d5742d560039522cf642aa1633dbacae8c438b
- Git branch: main
- Working tree at handoff: dirty
- Current IBM stage: 08 — Evaluation
- Next IBM stage: Business Understanding

## Current state

Neural network investigation (EXP-018..031 across 4 preserved exp/nn-* branches, merged into main at 72d5742) beat both the four-week average (1.35886 MAE) and XGBoost (1.35515 MAE). Best Track A mean-calibrated model: 3-seed 5-flag DCN-ResNet Poisson ensemble (EXP-031-trackA: 1.34738 MAE, 2.58295 RMSE, +0.00006 bias); best single-seed Track A: Joint 8-dim SAE Poisson (EXP-029: 1.34812 MAE, 2.58647 RMSE); best Track B MAE: Negative Binomial exact median (EXP-025: 1.26938 MAE) and 3-seed direct L1 (EXP-031-l1: 1.27693 MAE). The 9.67M-row v005 test split remains strictly sealed.

## Decisions and evidence

See the numbered IBM artifacts, experiment records, evidence gates, and artifact manifest.

## Blockers and unknowns

Business thresholds (CHK-001), midnight-as-of / forward-in-time leakage evidence (CHK-003), date-level cluster uncertainty (CHK-005), deployment owner (CHK-007), and feedback plan (CHK-008) remain open; test split stays sealed.

## Open work and checks

- Open work items: 6
- Unpassed evidence gates: 5

## Most recent experiment

EXP-031

## Exact next action

Confirm with the owner whether to run held-out v005 test-split evaluation on Track A (EXP-031-trackA / EXP-029), Track B (EXP-025 nb_exact_median / EXP-031-l1), or both, and whether to evaluate forward-in-time drift on v001.
