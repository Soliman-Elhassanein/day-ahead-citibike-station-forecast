<!-- History entry: 001; IBM step: 01; Created: 2026-12-16T10:42:07+00:00; Reason: Study created. -->

# 01 — Business Understanding: spark-mllib-partition-experiment

Status: Complete

## Business Context

- Situation and domain: Course project assignment (course file `Spark_MLlib_Project_345882.pdf`, assigned Week 10, presented Week 15). Coursework only; graded 10% (weeks 11–12) + 5% (weeks 14–15). *From stakeholder (instructor).*
- Problem or opportunity: Investigate how the number of input data partitions affects preparation time, training time, evaluation time, and predictive performance for two Spark MLlib classifiers, through a controlled experiment with repeated measurements and Spark execution evidence. *From stakeholder (assignment).*
- Current decision or process: None; this is a first controlled partition study for the course. The prior station-rebalancing study (001) benchmarked Spark job scalability with input rows and executor threads (EXP-043) and shuffle/partition settings (EXP-044), but not input-partition effects on model training. *Observed (study 001 record).*
- Why the issue matters now: Notebook due 24 Dec 2026; presentations start 26 Dec 2026. *From stakeholder (assignment).*

## Stakeholders and Decisions

| Stakeholder | Role | Decision or action informed | Value expected |
|---|---|---|---|
| Instructor | Grader | Grades the notebook (10% + 5%) and the 15-minute presentation | Course credit |
| Course audience | Presentation attendees | Understand the experiment and its reasoning | Learning |
| Project owner | Student | Chooses datasets, classifiers, layouts; supplies prepared station-hour data and GPU/Spark machine | Completed assignment on time |

## Objectives and Success

- Business objective: Submit one reproducible Jupyter notebook and give a 15-minute presentation answering the assignment's four questions: partition-count effects on each timing phase and combined time; which setting is fastest per model and whether the advantage is consistent across repetitions; whether predictive performance stays similar across layouts including per-class recall; and which Spark evidence explains the observed patterns. *From stakeholder (assignment).*
- Observable outcome: Notebook with visible outputs, labeled figures, raw per-repetition results table, three required plots, Spark execution evidence, and a discussion of findings and limitations. *From stakeholder (assignment).*
- Current baseline: The unchanged input-partition baseline (`training_base.getNumPartitions()` / `test_base.getNumPartitions()`), labeled separately from explicit repartition settings even when counts coincide. *From stakeholder (assignment).*
- Success threshold and decision rule: The assignment states a careful experiment that finds no speedup is a valid result; the aim is sound implementation, fair measurement, and clear reasoning. Grade thresholds are the instructor's, not numeric model targets. Predictive performance is expected to remain similar across layouts; large performance swings would indicate a measurement or implementation fault, not a real partition effect. *From stakeholder (assignment); rule inferred.*
- Deadline or decision cadence: Notebook submitted by 24 Dec 2026; presentation in Week 15 (from 26 Dec 2026). Intermediate milestones suggested per the assignment timeline. *From stakeholder (assignment).*

## Scope and Constraints

- Population and unit of interest: One row per prepared station-hour observation (station × hour), drawn from the prepared station-hour dataset of study 001 (v005/v006 exports). *Owner decision (2026-12-16): use the dataset already prepared; set aside the assignment's UCI dataset option.*
- Included: RDD-based `pyspark.mllib` classifiers only (assignment scope); two different classifier types with fixed settings; one binary classification task; one fixed train/test split created before any repartitioning; unchanged baseline plus partition layouts in {1, C, 2C, 2C+1} with C = local[n] cores; repeated timed repetitions after an untimed warm-up; fixed local[n] master and driver memory recorded; three required plots; raw results table. *From stakeholder (assignment).*
- Excluded: DataFrame/ML pipelines as the modeling path; local scikit-learn fits replacing the distributed workload; repeated `randomSplit` after repartitioning; changing model settings, preprocessing, resources, or train/test membership between layouts. *From stakeholder (assignment).*
- Intended use: Coursework submission and in-class presentation demonstrating fair measurement and Spark evidence-based reasoning. *From stakeholder (assignment).*
- Prohibited use: No live operational use; raw data stays out of Git (project principles). Reuse of study 001's sealed test split as scoring evidence is prohibited; this is a separate coursework artifact, not study evidence. *Project principles; owner decision (2026-12-16).*
- Privacy, fairness, safety, legal, time, or cost constraints: Public Citi Bike data only; CPU-only mllib training is permitted for this coursework even though study 001's principles bar CPU-only MLlib for full-scale study training. Machine is shared with another project (GPU ~9 GB constraint affects study 001 only; this study is CPU-based). *Project principles; owner decision (2026-12-16).*

## Assumptions and Open Questions

- Assumption (owner decision, 2026-12-16): binary label = high-demand station-hour flag (departures above the training-set 90th percentile, threshold computed on training rows only). Fallback if unusable: net-flow imbalance label.
- Assumption (owner decision, 2026-12-16): two classifiers = `LogisticRegressionWithLBFGS` and `DecisionTree.trainClassifier`, settings chosen on training data only and fixed.
- Assumption (owner decision, 2026-12-16): one seeded subsample of ~2M rows, taken once and recorded, per the assignment's subsample clause.
- Assumption (owner decision, 2026-12-16): fixed resources local[8] with recorded driver memory; layouts = baseline + {1, 8, 16, 17}.
- Open: submission channel and presentation slot to confirm with the instructor. *From stakeholder (assignment).*
- Open: team composition (group of 2 allowed); contribution statement required in the notebook. *From stakeholder (assignment).*

## Evidence Provenance

Assignment scope, deliverables, deadlines, and grading: *from stakeholder* (course assignment PDF, pages 1–4, received 2026-12-16). Prepared-dataset reuse, label, classifiers, subsample size, resources, and study separation: *owner decision* (2026-12-16, this session). Prior benchmark context: *observed* (study 001 EXP-043/EXP-044 records). Coursework-not-study-evidence rule: *inferred* from project principles' full-scale-training clause.
