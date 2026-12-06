# Handoff — 001-day-ahead-station-rebalancing-forecast

- Updated: 2026-12-06T19:34:35+00:00
- Git base commit: 77e169e00e2ee56a19f5f0fe2645acb006deefb9
- Git branch: main
- Working tree at handoff: dirty
- Current IBM stage: 08 — Evaluation
- Next IBM stage: Business Understanding

## Current state

EXP-037 feature importance done on v006 validation: four-week history dominates every shortlisted model; calendar inputs worth 0.07-0.10 MAE, led by hour. Spark pipeline state unchanged: Track B NB median shortlisted, Track A unstable, test sealed.

## Decisions and evidence

See the numbered IBM artifacts, experiment records, evidence gates, and artifact manifest.

## Blockers and unknowns

Track A run-to-run instability; business thresholds (CHK-001); midnight-as-of leakage evidence (CHK-003); deployment owner and feedback plan.

## Open work and checks

- Open work items: 7
- Unpassed evidence gates: 4

## Most recent experiment

EXP-037

## Exact next action

W-026: stabilize Track A training on the Spark GPU path (EXP-037 suggests also testing Track A without variance inputs), then write a new test pre-registration. Owner items still open: CHK-001, CHK-003, CHK-007, CHK-008.
