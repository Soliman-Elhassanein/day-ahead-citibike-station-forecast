# Data Science Principles

These rules govern every study in this project. Replace every `[TODO]` with a
specific, testable statement.

Rules below include owner decisions from 2026-11-30, the Spark decision from 2026-12-01, and the whole-project big-data Spark revision from 2026-12-05. Items marked
`[TODO]` are not decided.

## Business and Decision Standard

- Decisions that data science may support: Forecasts advise operators on which stations need action and when. Coursework only.
- Minimum evidence required before acting: [TODO: not decided]
- Cost of false positive vs. false negative: [TODO: not decided]

## Data Governance

- Allowed data sources and purposes: Public Citi Bike trip data and the downloaded station status archives (Kaggle `rosenthal/citi-bike-stations` and The Open Bus), with sources credited. Coursework only.
- Sensitive-data handling and retention: Keep raw data out of Git. [TODO: retention not decided]
- Prohibited uses or features: Do not use rider details. No live operational use.

## Analytic Integrity

- Leakage prevention rule: A forecast uses only information available before its midnight forecast time.
- Required baseline: [TODO: not decided]
- Reproducibility standard (seeds, environments, data versions): Results can be reproduced from raw data with code. [TODO: seed and environment rules not decided]
- Rules for multiple comparisons and metric selection: [TODO: not decided]

## Modeling and Evaluation Standard

- Required comparison or baseline: [TODO: not decided]
- Required uncertainty, robustness, and subgroup evidence: [TODO: not decided]
- Conditions that invalidate an evaluation: [TODO: not decided]

## Deployment and Feedback Standard

- Required review/approval: [TODO: not decided]
- Monitoring or revalidation expectation: [TODO: not decided]
- Conditions that require stopping or rolling back: [TODO: not decided]

These principles apply to descriptive, diagnostic, predictive, prescriptive,
causal, forecasting, and experimental work. They do not assume that every study
produces a machine-learning model.

## Version Control

- Git version control is mandatory for every DataScienceKit project.
- Each agent inspects repository state before work and preserves unrelated
  changes.
- Each coherent methodology or analysis change is committed before handoff.
- Commits exclude credentials, raw/private data, caches, and large generated
  output.
- Pushing remains an explicit user-authorized action.

## Big-Data and Apache Spark Standard

Owner decision, 2026-12-01 (expanded 2026-12-05): treat the whole project as a big-data project and use Apache Spark end to end across full-scale data processing, modeling, and evaluation.

- Apache Spark is the required engine across every full-scale stage of the project: ingestion, data-quality aggregation, joins, hourly aggregation, feature preparation, feature reduction, model training, and model evaluation/scoring. Record Spark execution details and row counts for every full-scale run.
- Use explicit schemas, preserve raw inputs, and write reproducible Parquet stages with partitioning justified by the actual queries and data sizes. Avoid unbounded `collect()`, `toPandas()`, or loading full raw or prepared splits (such as full train/validation/test Parquet tables) into local driver memory (NumPy/PyArrow/pandas); any driver-side extraction must be explicitly bounded or aggregated.
- Record the Spark, Python, and Java versions, resource settings, and source fingerprints with pipeline and modeling runs. Pin compatible versions when the runtime is selected and tested.
- Existing pandas/DuckDB exploration and prior standalone local Python modeling runs (`EXP-010`–`EXP-031` using standalone PyTorch, XGBoost, and scikit-learn) remain preserved as prior evidence, not Spark-compliant full-scale pipelines. All new full-scale data, modeling, and evaluation work must run on Apache Spark (for example Spark MLlib, Spark-integrated XGBoost, or Spark-distributed PyTorch/scoring); small bounded summaries and plots may still use local tools.
- Owner decision, 2026-12-05: model training runs on the local NVIDIA GPU through Spark-integrated launchers — PySpark `TorchDistributor` (`local_mode=True`, `use_gpu=True`) for neural networks and `xgboost.spark` with `device="cuda"` for boosted trees. CPU-only Spark MLlib learners are not used for full-scale training. The training process may hold the training split in GPU memory, filled batch by batch from Spark-written Parquet shards so host memory stays bounded. Batch scoring uses Spark `predict_batch_udf` with models on the GPU.
- Execution uses local Apache Spark unless the owner approves a multi-node cluster, cloud service, or paid infrastructure. Specific Spark modeling libraries and evaluation criteria remain open for study-level selection.
