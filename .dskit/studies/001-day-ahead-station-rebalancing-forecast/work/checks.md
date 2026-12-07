# Evidence Gates — Day-ahead station rebalancing forecast

A gate passes only when its evidence points to a durable artifact, experiment, or
record. `Passed` without evidence fails validation.

| ID | Gate | Status | Evidence |
|---|---|---|---|
| CHK-001 | Business success threshold declared | Pending | [TODO: success criteria not decided; see history/003-01-business-understanding.md and history/022-02-analytic-approach.md] |
| CHK-002 | Data snapshot fingerprint recorded | Passed | artifacts/manifest.md (SHA-256 for 8 trip zips and 5 station status files; ART-015 and ART-016–ART-019 cover supplemental files; ART-024–ART-029 fingerprint completed 2021–2026 annual files, with unresolved quality/reuse checks; ART-030 fingerprints the prepared exploratory snapshot; ART-031 fingerprints full-run aggregate evidence; ART-034 pins the pilot; ART-035–ART-039 pin the archive-wide evidence); ART-045 pins the verified Open Bus monthly source snapshot. ART-047 pins training snapshot v003. ART-048 pins export v004. ART-050 pins export v005. |
| CHK-003 | Leakage audit completed | Pending | EXP-005 verified split isolation and four-week history timing for the retrospective dataset. Public archive release times and the retrospective station crosswalk cannot establish a midnight-as-of evaluation. |
| CHK-004 | Baseline evaluated | Passed | EXP-010 scored the baseline on the sample. EXP-012 checked it on the full validation split. |
| CHK-005 | Uncertainty reported | Passed | EXP-031 3-seed stability (`mean ± std`). EXP-033: 2,000-resample bootstrap over the 204 validation dates (seed 42) with 95% intervals for every candidate's MAE, RMSE and bias and paired MAE deltas vs four-week and XGBoost (reports/modeling/spark_gpu/score_validation.json). Result: only median forecasts beat four-week with an interval entirely below 0. Feature-importance results (EXP-037–EXP-042) carry date-clustered 95% intervals; EXP-039 also reports the retraining seed gap (0.006 MAE). |
| CHK-006 | Evaluation links experiment IDs | Passed | history/031-08-evaluation.md links EXP-010. history/034-08-evaluation.md links EXP-012. history/036-08-evaluation.md links EXP-013. history/038-08-evaluation.md links the full grid. history/041-08-evaluation.md links EXP-018 through EXP-031. history/042-08-evaluation.md links EXP-032 through EXP-036. history/043-08-evaluation.md links EXP-037 through EXP-042. |
| CHK-007 | Deployment owner named | Pending | [TODO] |
| CHK-008 | Feedback plan defined | Pending | [TODO] |

Allowed statuses: `Pending`, `Blocked`, `Failed`, `Passed`, `Not applicable`.
`Not applicable` requires a reason and approving owner in Evidence.
