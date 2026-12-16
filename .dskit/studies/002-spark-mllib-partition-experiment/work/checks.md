# Evidence Gates — spark-mllib-partition-experiment

A gate passes only when its evidence points to a durable artifact, experiment, or
record. `Passed` without evidence fails validation.

| ID | Gate | Status | Evidence |
|---|---|---|---|
| CHK-001 | Business success threshold declared | Passed | history/001-01-business-understanding.md: the assignment declares its own rule — a careful experiment that finds no speedup is valid; the aim is sound implementation, fair measurement, and clear reasoning, graded by the instructor (10% + 5%). |
| CHK-002 | Data snapshot fingerprint recorded | Passed | artifacts/manifest.md: ART-001 (subsample tree sha256:c602bc74…) sampled from the registered v006 snapshot (tree sha256:9e843c21…, study 001 ART-050 lineage); ART-002 pins the verification report. |
| CHK-003 | Leakage audit completed | Pending | [TODO] |
| CHK-004 | Baseline evaluated | Pending | [TODO] |
| CHK-005 | Uncertainty reported | Pending | [TODO] |
| CHK-006 | Evaluation links experiment IDs | Pending | [TODO] |
| CHK-007 | Deployment owner named | Pending | [TODO] |
| CHK-008 | Feedback plan defined | Pending | [TODO] |

Allowed statuses: `Pending`, `Blocked`, `Failed`, `Passed`, `Not applicable`.
`Not applicable` requires a reason and approving owner in Evidence.
