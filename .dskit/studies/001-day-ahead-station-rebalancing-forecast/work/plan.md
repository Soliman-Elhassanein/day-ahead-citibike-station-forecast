# Work Plan — Day-ahead station rebalancing forecast

Keep this table current. Use one durable row per independently verifiable unit of
data-science work. Never erase completed or abandoned work; update its status and
evidence.

| ID | Status | Depends on | IBM Stage | Work item | Evidence |
|---|---|---|---|---|---|
| W-001 | In progress | — | Business Understanding | Record objective, scope, thresholds and success rule; get owner approval | history/003-01-business-understanding.md (approved 2026-11-30; open items remain) |
| W-002 | In progress | W-001 | Analytic Approach | Approve target, baselines, measures and validation | history/022-02-analytic-approach.md (owner specified count outputs and calendar/history inputs; calendar scope, model and evaluation choices remain open) |
| W-003 | In progress | W-002 | Data Requirements | Specify target data, source APIs, time/geographic coverage, quality and governance | history/015-03-data-requirements.md (source coverage corrected; station-period, capacity and minimum coverage decisions remain open) |
| W-004 | In progress | W-003 | Data Collection | Register and fingerprint trip data (2013–2020 already downloaded, before this study) and any new data | history/012-04-data-collection.md; DATA_DOWNLOAD_STATUS.md / ART-014 (178/178 listed trip archives size-checked; eleven Kaggle station files plus separate supplemental sources present); artifacts/manifest.md (13 original raw files plus the supplemental Parquet fingerprinted; expanded ZIPs not all independently fingerprinted) |
| W-008 | Done | W-004 | Data Collection | Broaden station-history source search and verify public access | history/016-04-data-collection.md; artifacts/station-source-search-20261201.json; 2021–2026 Kaggle footers verified; Max Halford samples read |
| W-009 | Done | W-008 | Data Collection | Download missing 2021–2026 station files and check size, markers, metadata and fingerprints | history/018-04-data-collection.md; ART-024–ART-029; six complete files, 18.32 GB; EXP-001 / history/020 measures coverage and quality |
| W-007 | In progress | W-004 | Data Collection | Recover and assess MacWright station-history source | history/014-04-data-collection.md; ART-016–ART-019; short 2023 sample recovered, identity and reuse checks open |
| W-005 | Done | W-004, W-011 | Data Understanding | Use Spark for the full station-hour coverage audit; review earlier notebook evidence | history/020-05-data-understanding.md; EXP-001 completed; ART-030–ART-033; reports/spark_eda/verification.md; all-source scans, reconciled counts, nine boundary tests and clean-kernel notebooks passed |
| W-006 | Proposed | W-002 | Analytic Approach | Decide probability cut-off, success criteria, measures, unmet-need definition, model, baselines, data periods and station scope | [TODO: owner decisions] |
| W-010 | Done | — | Analytic Approach | Record owner decision to treat the study as large-data work using Spark | history/019-02-analytic-approach.md; .dskit/memory/principles.md |
| W-011 | Done | W-010 | Data Preparation | Inspect resources, pin compatible PySpark runtime, and verify bounded Parquet read/aggregation | spark-runtime.json; requirements.txt; src/citibike_spark/runtime.py; 9 boundary checks passed on Java 21 / Spark 4.3.0 |
| W-012 | Done | W-005 | Data Understanding | Search operator records and estimate candidate addition/removal intervals | EXP-002, ART-034, notebooks/rebalancing.ipynb |

| W-013 | Done | W-012 | Data Understanding | Extend rebalancing tests across downloaded years and check official totals | EXP-003, ART-035–ART-039, notebooks/rebalancing.ipynb |
| W-014 | Done | W-005 | Data Preparation | Build retrospective hourly departures and arrivals dataset | EXP-005 published and verified version 001. See reports/spark_eda/training_data_v001.json. |

| W-015 | Done | W-008 | Data Collection | Download Open Bus raw NYC station data for March 2015 through November 2018 | 45 files and 2,738,319,636 bytes verified. See history/025-04-data-collection.md and reports/open_bus_station_archive.json. |

| W-016 | Done | W-015 | Data Preparation | Generate observed Open Bus station-hour rows | EXP-007; reports/spark_eda/open_bus_station_hourly.json. |
| W-017 | Done | W-014 | Data Preparation | Remove redundant calendar flags from the training snapshot | EXP-008 and reports/spark_eda/training_data_v003.json. |
| W-018 | Done | W-017 | Data Preparation | Export training rows without the date and UTC timestamps | EXP-009 and reports/spark_eda/training_data_v004.json. |
| W-019 | Done | W-018 | Modeling and Evaluation | Run the fixed grid of six representations and three count predictors | EXP-010 and reports/modeling/retrospective_grid.json. |
| W-020 | Done | W-018 | Data Preparation | Export rows with both observed trip counts | EXP-011 and reports/spark_eda/training_data_v005.json. |
| W-021 | Done | W-019, W-020 | Modeling and Evaluation | Fit shortlisted models on all labeled v005 training rows | EXP-012 and reports/modeling/v005_full_training.json. |
| W-022 | Done | W-021 | Modeling and Evaluation | Compare three 64-neuron hidden layers with the earlier network | EXP-013 and reports/modeling/v005_nn_64_64_64.json. |
| W-023 | Done | W-021, W-022 | Modeling and Evaluation | Fill the missing full-data grid combinations | EXP-016, EXP-017, and reports/modeling/v005_missing_grid.json. |
| W-024 | Done | W-023 | Modeling and Evaluation | Investigate and improve neural network optimization, features, architectures, losses, and ensembles on v005 | EXP-018–EXP-031 across branches exp/nn-*; reports/modeling/nn_investigation/branch{1..4}_*.json; history/041-08-evaluation.md. |
| W-025 | Done | W-024 | Modeling and Evaluation | Migrate full-scale modeling and evaluation to Apache Spark with GPU training | EXP-032–EXP-035; src/citibike_spark/spark_gpu.py; reports/modeling/spark_gpu/. Spark prep and statistics, TorchDistributor (GPU) networks, xgboost.spark (GPU), Spark GPU scoring. Feature reductions (PCA/SVD/ICA/AE) not migrated: EXP-010/016/017 showed no gain and none is shortlisted. |
| W-026 | Proposed | W-025 | Modeling and Evaluation | Stabilize Track A training (spread across seeds and row orders) on the Spark GPU path, then write a new test pre-registration | EXP-034 (Track A ensemble 1.35217 vs prior 1.34738; best checkpoints at step 0.5–1.0); EXP-036 blocked |
| W-027 | Done | W-025 | Modeling and Evaluation | Feature importance of the shortlisted Spark-trained models on validation | EXP-037; src/citibike_spark/feature_importance.py; reports/modeling/feature_importance/. |
| W-028 | Done | W-027 | Modeling and Evaluation | Literature-guided feature-importance study: conditional permutation, drop-group retraining, ALE and interactions, SAGE, regime and stability analysis | EXP-038–EXP-042; history/043-08-evaluation.md; reports/modeling/feature_importance/ (figures, methods_survey.md). |
| W-029 | Done | W-025 | Data Preparation | Benchmark Spark job scalability with input rows (k of 64 train shards, 0.7M–44.6M) and executor threads (4–24), with event-log stage evidence | EXP-043; reports/spark_bench/scaling.json (ART-079); src/citibike_spark/spark_bench.py; history/044-06-data-preparation.md. |
| W-030 | Done | W-029 | Data Preparation | Benchmark shuffle and partition behavior: spark.sql.shuffle.partitions sweep, AQE on/off, export shard-count sweep | EXP-044; reports/spark_bench/shuffle_partitioning.json (ART-080); src/citibike_spark/spark_bench.py; history/044-06-data-preparation.md. |

Allowed statuses: `Proposed`, `Ready`, `In progress`, `Blocked`, `Done`, `Abandoned`.
