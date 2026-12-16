<!-- History entry: 011; IBM step: 10; Created: 2026-12-16T11:22:07+00:00; Reason: Deliverables assembled (notebook ART-012, deck); defining the feedback plan for the coursework submission. -->

# 10 — Feedback: spark-mllib-partition-experiment

Status: In progress (feedback collection planned; no feedback received yet)

## Feedback Source and Collection Method

- Source: the course instructor's grade on the notebook (10% + 5% components, due 24 December) and the Week-15 in-class presentation and Q&A (from 26 December).
- Collection method: read the graded feedback and note presentation questions; record them here when they arrive.

## Observed Outcomes

- None yet: no feedback exists at time of writing. This section is filled after submission and presentation.

## Stakeholder Response and Unintended Effects

- Pending. Anticipated question areas from the assignment's rubric: fairness of the timing boundaries, the tree's small metric variation across layouts, and the "no speedup" conclusion's limits — all pre-addressed in the notebook's discussion and the deck.

## Changed Assumptions and Lessons

- So far (mid-study lessons, recorded honestly): the mllib RDD API works under Spark 4.3.0 but its categorical features are strictly 0-based (v006's 1-based day_of_week/month needed one extra unused bin each); pyspark in this build has `setThreshold` but no `threshold` setter; Spark requires the event-log directory to pre-exist. These are captured in EXP-002's deviations.
- The station-hour dataset needed only label + imputation to serve a binary classification coursework: the prepared-data investment transferred cleanly.

## Next Review

- After the graded notebook and presentation (expected late December / January). If the feedback requires changes, revisit the named IBM stage with `dskit step` rather than editing completed artifacts.
- Owner items still open: confirm the submission channel and presentation slot; update the notebook's contribution statement if presenting as a pair.
