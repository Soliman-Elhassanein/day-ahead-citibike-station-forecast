# Handoff — 001-day-ahead-station-rebalancing-forecast

- Updated: 2026-12-07T05:57:19+00:00
- Git base commit: 8cbc00db1a6dccf26acc1251e1e933a18767d06f
- Git branch: main
- Working tree at handoff: dirty
- Current IBM stage: 08 — Evaluation
- Next IBM stage: Business Understanding

## Current state

Feature-importance study complete (EXP-037..042, history/043) and documentation audited (README, report indexes, records). Four-week history dominates by every method; hour is the only calendar input with clear unique value; other calendar inputs matter little on average but a lot on holidays. Test split still sealed; Track B shortlisted; Track A unstable.

## Decisions and evidence

See the numbered IBM artifacts, experiment records, evidence gates, and artifact manifest.

## Blockers and unknowns

Track A run-to-run instability; business thresholds (CHK-001); midnight-as-of leakage evidence (CHK-003); deployment owner and feedback plan; GPU shared with another project (runs need about 9 GB free).

## Open work and checks

- Open work items: 7
- Unpassed evidence gates: 4

## Most recent experiment

EXP-042

## Exact next action

W-026: stabilize Track A training on the Spark GPU path, then write a new test pre-registration that adds holiday-date and rush-hour error slices. Optional (thought TH-20261207-89c497): reduced-input retraining. Owner items still open: CHK-001, CHK-003, CHK-007, CHK-008.
