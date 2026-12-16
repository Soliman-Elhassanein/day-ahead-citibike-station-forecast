# Handoff — 002-spark-mllib-partition-experiment

- Updated: 2026-12-16T11:02:11+00:00
- Git base commit: fe3a0822bc1abb19930f529dcecd6da40f2ff712
- Git branch: main
- Working tree at handoff: dirty
- Current IBM stage: 04 — Data Collection
- Next IBM stage: Data Understanding

## Current state

Stages 1-4 complete for study 002 (Spark MLlib partition coursework): business understanding, analytic approach, data requirements, and collection (EXP-001 subsample: 2,000,404 rows, seed 42, zero nulls, ART-001/ART-002). Subsample drawn once from pooled v006 train+validation; study 001's test split untouched. Label: high-demand flag at the train-set 90th-percentile departures threshold; classifiers: LogisticRegressionWithLBFGS + DecisionTree.trainClassifier; layouts: baseline + {1, 8, 16, 17} on local[8].

## Decisions and evidence

See the numbered IBM artifacts, experiment records, evidence gates, and artifact manifest.

## Blockers and unknowns

mllib RDD API availability under Spark 4.3.0 to be verified before the sweep; submission channel and presentation slot unconfirmed

## Open work and checks

- Open work items: 7
- Unpassed evidence gates: 6

## Most recent experiment

EXP-001

## Exact next action

W-005: stage 5 data-understanding checks on the subsample (class balance at the 90th-percentile threshold, feature ranges, duplicates), then the prepare step (label + one-time seeded split) and base RDDs.
