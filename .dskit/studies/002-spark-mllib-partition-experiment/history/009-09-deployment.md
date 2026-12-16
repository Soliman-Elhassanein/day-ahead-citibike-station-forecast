<!-- History entry: 009; IBM step: 09; Created: 2026-12-16T13:45:00+00:00; Reason: Evaluation passed all predeclared rules; assembling the coursework deliverables (notebook, then presentation). -->

# 09 — Deployment: spark-mllib-partition-experiment

Status: Complete

## Result Being Deployed

For this coursework, deployment means delivering the approved experiment and its conclusions to the course: a reproducible notebook and a 15-minute presentation. The evaluated result (EXP-002, history/008): input partitions change how work is divided, not how much work exists; a single partition starves cores (2.7–3.6× slower training); layouts 8/16/17 are within spread; predictive metrics are stable across layouts.

## Recipients and Intended Use

- Recipient: the course instructor (grader) and the class audience (Week 15, from 26 December).
- Intended use: assessment of the assignment deliverables and presentation of the experiment's reasoning and findings.
- Prohibited use: operational rebalancing decisions, study-001 evidence, or claims beyond local[8] / this dataset / these two learners.

## Versioned Deliverables

| Deliverable | Path | Registration |
|---|---|---|
| Reproducible notebook (assignment's required section order, executed with visible outputs) | `notebooks/spark_mllib_partition.ipynb` | ART-012 |
| 15-minute presentation (HTML deck + printed PDF, 11 slides, one slide per page, verified) | `visualizations/spark-mllib-presentation.html` / `.pdf` | ART-013 (html) / ART-014 (pdf) |
| Raw results table, summary, and three required plots | `reports/mllib_partition/sweep_raw.jsonl`, `sweep_summary.json`, `figures/*.png` | ART-007..011 |

Notebook builder (source of the notebook's cells): `reports/mllib_partition/build_notebook.py`; executed via `jupyter nbconvert --execute` (14 cells, no errors; the sweep cell is idempotent and skips the 30 already-recorded runs).

## Interpretation and Caveats

- The "no speedup among parallel layouts" conclusion is specific to `local[8]`, ~2M rows, 17 dense features, LR/LBFGS and a depth-6 tree; the caveats in history/008 (proxy label, row-level split, median imputation, JVM BLAS fallback) are stated in the notebook's discussion and the deck's limitations card.
- The submission channel and presentation slot are to be confirmed with the instructor (owner item); the notebook is due 24 December.

## Human Approval, Fallback, and Stop Rules

- Approval: the project owner (student) approves submission; no submission, publication, or communication happens outside the project without that approval (none has been requested yet).
- Fallback: if the notebook must be re-executed on a fresh machine, the frozen subsample/split Parquet must be regenerated first (one-time commands recorded in EXP-001 and stage 6); all reports and plots regenerate from `sweep_raw.jsonl` without re-running Spark.
- Outcome measures: assignment grade (10% + 5%), successful 15-minute presentation.
- Stop/revalidation: if the instructor's requirements change (e.g., a different submission channel or a required change of classifiers), revisit stage 2 via `dskit step 2` rather than silently changing completed evidence.
