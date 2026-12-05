# Handoff — 001-day-ahead-station-rebalancing-forecast

- Updated: 2026-12-05T09:45:17+00:00
- Git base commit: 4d99bbb58d1daaac9f605084254f61c8de0c2775
- Git branch: main
- Working tree at handoff: clean
- Current IBM stage: 08 — Evaluation
- Next IBM stage: Business Understanding

## Current state

Spark pipeline with GPU training is in place (src/citibike_spark/spark_gpu.py): Spark builds v006 and train statistics, TorchDistributor trains the networks on the RTX 5070 Ti, xgboost.spark trains on cuda, and Spark predict_batch_udf scores on the GPU (EXP-032..035). Validation: NB median 1.26967 MAE (clearly beats four-week, 204-date CI of the gap [-0.109, -0.071]); Spark Track A ensemble 1.35217 did not reproduce 1.34738; no mean model beats four-week with a CI below 0. CHK-005 passed. Test stays sealed: the pre-registered Track A unseal condition failed (EXP-036 blocked).

## Decisions and evidence

See the numbered IBM artifacts, experiment records, evidence gates, and artifact manifest.

## Blockers and unknowns

Track A run-to-run instability; business thresholds (CHK-001); midnight-as-of leakage evidence (CHK-003); deployment owner and feedback plan.

## Open work and checks

- Open work items: 7
- Unpassed evidence gates: 4

## Most recent experiment

EXP-036

## Exact next action

W-026: stabilize Track A training (more seeds or a lower learning rate and longer schedule, checkpoint selection less sensitive to early noise) on the Spark GPU path, then write a new test pre-registration. Owner items still open: CHK-001, CHK-003, CHK-007, CHK-008.
