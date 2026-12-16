# Evidence Gates — spark-mllib-partition-experiment

A gate passes only when its evidence points to a durable artifact, experiment, or
record. `Passed` without evidence fails validation.

| ID | Gate | Status | Evidence |
|---|---|---|---|
| CHK-001 | Business success threshold declared | Passed | history/001-01-business-understanding.md: the assignment declares its own rule — a careful experiment that finds no speedup is valid; the aim is sound implementation, fair measurement, and clear reasoning, graded by the instructor (10% + 5%). |
| CHK-002 | Data snapshot fingerprint recorded | Passed | artifacts/manifest.md: ART-001 (subsample tree sha256:c602bc74…) sampled from the registered v006 snapshot (tree sha256:9e843c21…, study 001 ART-050 lineage); ART-002 pins the verification report. |
| CHK-003 | Leakage audit completed | Passed | history/005-05-data-understanding.md: all features inherited from v006's midnight-as-of construction; label threshold and imputation medians fit on training rows only after the one-time split; was_empty/was_full excluded as outcome-derived; v006 test split never read. Inherited study-001 timing caveat recorded as a limitation, out of scope for this runtime coursework. |
| CHK-004 | Baseline evaluated | Passed | history/007-07-modeling.md and EXP-002: the unchanged baseline layout (7 partitions) is evaluated per model with 3 timed repetitions in every comparison (ART-007/008). |
| CHK-005 | Uncertainty reported | Passed | EXP-002: 3 timed repetitions per cell after untimed warm-up; per-cell median/min/max in ART-008, spreads visible in plots ART-009/010/011; event-log task/shuffle/spill evidence per timed window. |
| CHK-006 | Evaluation links experiment IDs | Passed | history/008-08-evaluation.md links EXP-002 and ART-006 through ART-011; the raw results table (ART-007) carries one row per model, layout, and repetition with actual partition counts and all required timings and metrics. |
| CHK-007 | Deployment owner named | Passed | history/009-09-deployment.md: the deliverable owner is the project owner (student), who approves submission to the course instructor; no external publication without owner approval. |
| CHK-008 | Feedback plan defined | Passed | history/010-10-feedback.md: feedback comes from the instructor's grade (notebook due 24 Dec) and the Week-15 presentation Q&A (from 26 Dec), to be recorded in stage 10 when received; anticipated question areas pre-addressed. |

Allowed statuses: `Pending`, `Blocked`, `Failed`, `Passed`, `Not applicable`.
`Not applicable` requires a reason and approving owner in Evidence.
