# Data Science Principles

These rules govern every study in this project. Replace every `[TODO]` with a
specific, testable statement.

Rules below include owner decisions from 2026-11-30 and the Spark processing decision from 2026-12-01. Items marked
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

## Large-Data Processing Standard

Owner decision, 2026-12-01: treat this as a large-data project and use Apache Spark.

- Apache Spark is the required engine for full-scale ingestion, data-quality aggregation, joins, hourly aggregation and feature preparation. Record Spark execution and row counts when these pipeline stages are implemented.
- Use explicit schemas, preserve raw inputs, and write reproducible Parquet stages with partitioning justified by the actual queries and data sizes. Avoid unbounded collect() or toPandas() on raw or full-resolution station data; any driver-side extraction must be explicitly bounded or aggregated.
- Record the Spark, Python and Java versions, resource settings and source fingerprints with pipeline runs. Pin compatible versions when the runtime is selected and tested.
- Existing pandas/DuckDB exploration remains prior evidence. New full-scale pipeline work follows the Spark decision; small summaries and plots may use local tools.
- The owner has not selected a cluster, cloud service, paid infrastructure or modeling library. Resolve execution resources during setup; model and evaluation decisions remain open.
