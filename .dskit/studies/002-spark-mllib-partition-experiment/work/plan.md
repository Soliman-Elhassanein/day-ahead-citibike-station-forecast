# Work Plan — spark-mllib-partition-experiment

Keep this table current. Use one durable row per independently verifiable unit of
data-science work. Never erase completed or abandoned work; update its status and
evidence.

| ID | Status | Depends on | IBM Stage | Work item | Evidence |
|---|---|---|---|---|---|
| W-001 | Done | — | Business Understanding | Record objective, scope, deadlines, success rule, and constraints from the course assignment | history/001-01-business-understanding.md (assignment PDF pp. 1–4; owner decisions 2026-12-16) |
| W-002 | Done | W-001 | Analytic Approach | Define the analytic question, approach, evidence design, falsification conditions | history/002-02-analytic-approach.md |
| W-003 | Done | W-002 | Data Requirements | Specify the binary label, features, subsample, split, and reuse of the prepared station-hour dataset | history/003-03-data-requirements.md |
| W-004 | Done | W-003 | Data Collection | Take the one-time seeded subsample from the prepared dataset; fingerprint and register it | EXP-001, ART-001, ART-002, reports/mllib_partition/subsample.json |
| W-005 | Done | W-004 | Data Understanding | Verify subsample class balance, feature ranges, missing values, and label threshold definition | history/005-05-data-understanding.md; reports/mllib_partition/data_understanding.json |
| W-006 | Done | W-005 | Data Preparation | Build persisted training_base/test_base RDDs of LabeledPoint with a fixed split created before any repartitioning | history/006-06-data-preparation.md; ART-003/ART-004/ART-005; frozen Parquet splits written |
| W-007 | Done | W-006 | Modeling | Implement both mllib classifiers with fixed settings; untimed warm-up; verify timing boundaries | history/007-07-modeling.md; reports/mllib_partition/model_settings.json (ART-006) |
| W-008 | Done | W-007 | Modeling and Evaluation | Run the repeated partition sweep (baseline + {1, C, 2C, 2C+1}, C=8) and collect raw results + Spark evidence | EXP-002; sweep_raw.jsonl (ART-007); sweep_summary.json (ART-008) |
| W-009 | Done | W-008 | Evaluation | Summarize timings and metrics, produce the three required plots, verify predictive stability across layouts | history/008-08-evaluation.md; ART-009/010/011 |
| W-010 | Done | W-009 | Deployment | Assemble the reproducible notebook in the assignment's required section order | notebooks/spark_mllib_partition.ipynb (ART-012), executed, 14 cells, no errors |
| W-011 | Done | W-010 | Deployment | Build the 15-minute presentation | visualizations/spark-mllib-presentation.html (ART-013) + .pdf (ART-014), 11 slides, one per page |

Allowed statuses: `Proposed`, `Ready`, `In progress`, `Blocked`, `Done`, `Abandoned`.
