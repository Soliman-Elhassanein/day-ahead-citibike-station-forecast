# Handoff — 002-spark-mllib-partition-experiment

- Updated: 2026-12-16T11:05:57+00:00
- Git base commit: 85d1f485a03ab8895c9f61171872797f5b7defba
- Git branch: main
- Working tree at handoff: dirty
- Current IBM stage: 06 — Data Preparation
- Next IBM stage: Modeling

## Current state

Stages 1-6 complete for study 002: subsample (2,000,404 rows, ART-001) verified and understood; frozen one-time split written with label (train-p90 threshold 7.0) and train-fit NaN imputation (medians 99.0 / 0.75 / 0.667). Splits: train 1,600,876 rows (9.34% positive), test 399,528 (9.42%); complete, disjoint, NaN-free (ART-003/004/005). Next: implement both mllib classifiers with fixed settings and the timing harness.

## Decisions and evidence

See the numbered IBM artifacts, experiment records, evidence gates, and artifact manifest.

## Blockers and unknowns

Submission channel and presentation slot unconfirmed (owner); team contribution statement pending

## Open work and checks

- Open work items: 5
- Unpassed evidence gates: 5

## Most recent experiment

EXP-001

## Exact next action

W-007: stage 7 modeling - implement LogisticRegressionWithLBFGS and DecisionTree.trainClassifier with fixed settings on the frozen splits, build the base RDDs, untimed warm-up, verify timing boundaries; then W-008 partition sweep (baseline + {1,8,16,17}, local[8]).
