# Citi Bike Station-Hour Forecast

Course project that forecasts hourly departures and arrivals at New York Citi Bike stations. Each forecast is made at New York midnight for the next 24 hours. The data pipeline also records whether a station hour reached zero available bikes or zero free docks. Those empty/full flags are used only to evaluate forecasts, never as model inputs. The work is for coursework only, with no live use.

The whole project runs as a big-data project on **Apache Spark (PySpark)**, locally on one machine, with model training and scoring on one NVIDIA GPU. The study follows the IBM Data Science Methodology and is recorded with DataScienceKit under `.dskit/`.

## Current status (2026-12-07)

- **Best model: Track B**, a negative-binomial DCN-ResNet network whose forecast is the exact median count. Validation MAE is **1.2697** trips per station-hour, against **1.3589** for the four-week same-slot average. The 95% interval of the gap is −0.109 to −0.071, from resampling the 204 validation dates (EXP-034).
- The Track A Poisson ensemble (1.3522) and XGBoost (1.3542) are not clearly better than the four-week average. Track A also gives different results from run to run (W-026).
- **The test split was scored once, on 2026-12-24** (206 dates, 9,674,736 rows). Mean MAE: network 1.246, XGBoost 1.326, four-week average 1.338. The 95% interval of the network minus the average is -0.117 to -0.069. This went ahead although one pre-registered condition (Track A) had failed, so it is not the pre-registered EXP-036 test ([result](reports/modeling/spark_gpu/live_test_result.json)).
- **Feature importance (EXP-037 to EXP-042):** six methods agree. The four-week history drives the forecasts. Hour of day is the only calendar input with clear value of its own. The other calendar inputs matter little on average but a lot on holidays.
- **Next step:** make Track A training stable, then write a new test pre-registration. The exact next action is in the [handoff](.dskit/studies/001-day-ahead-station-rebalancing-forecast/HANDOFF.md).

## Repository layout

| Path | Contents |
|---|---|
| `download_citibike.py`, `download_station_status.py` | Downloaders for the trip archives and the Kaggle station-status files |
| `src/citibike_spark/` | All pipeline code: Spark ingestion, exploration, datasets, modeling, scoring and feature importance |
| `src/citibike_spark/calendars/` | Curated federal holiday, school break and summer break dates |
| `notebooks/` | Exploration notebooks (`citibike`, `station_status`, `rebalancing`); they plot bounded Spark aggregates |
| `tests/` | Unit tests (`unittest`) |
| `reports/spark_eda/` | Exploration evidence and figures; start with its [README](reports/spark_eda/README.md) |
| `reports/modeling/` | Modeling and evaluation reports, by stage |
| `reports/spark_bench/` | Spark runtime benchmark reports (EXP-043, EXP-044) |
| `visualizations/` | Standalone HTML pages, such as the pipeline overview; see its [README](visualizations/README.md) |
| `docs/` | Discussion guides: [big-data side](docs/big-data-discussion.md), [ML side](docs/ml-discussion.md) |
| `.dskit/` | Study records: plan, decisions, experiments, evidence gates, artifacts, handoff |
| `data/` | Raw, interim and processed data, models and the local Java runtime. Not in Git |

## Setup

Use Python 3.11 or newer (tested with 3.14.8).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt            # Spark, pandas, notebooks
.venv/bin/pip install -r requirements-modeling.txt   # adds PyTorch, XGBoost, scikit-learn
.venv/bin/pip install -r requirements-dev.txt        # adds Ruff
PYTHONPATH=src .venv/bin/python -m citibike_spark.bootstrap
```

The bootstrap installs a checksum-pinned Eclipse Temurin Java 21 runtime under the ignored `data/tools/` folder. It does not change the system Java. The release and checksum are in `spark-runtime.json`. Spark is pinned to 4.3.0, and pandas to 2.3.3 to match Spark's pandas support (see the [Spark install notes](https://spark.apache.org/docs/4.3.0/api/python/getting_started/install.html)).

**Machine notes:**
- Defaults were chosen for a 62 GiB RAM, 24-thread machine with an RTX 5070 Ti (16 GB). Lower `--threads` and `--memory` on smaller machines.
- Spark shuffle files go to `~/.cache/citibike-spark/shuffle` on the Linux filesystem, to avoid slow NTFS writes. Set `CITIBIKE_SPARK_LOCAL_DIR` to move them.
- Keep several hundred GB free for extracted CSVs, Parquet outputs and shuffle files.
- GPU stages need about 9 GB of free GPU memory. Another program holding the GPU can make them fail with `CUBLAS_STATUS_ALLOC_FAILED`.

Start Jupyter Lab with `.venv/bin/jupyter lab`.

## Pipeline

Run the steps in order. Every full-scale step runs in Spark. Outputs under `data/` are not in Git.

### 1. Download the data

```bash
.venv/bin/python download_citibike.py --list   # list the 178 NYC and JC trip archives
.venv/bin/python download_citibike.py          # download to data/raw/, 4 at a time, resumable
.venv/bin/python download_station_status.py --from 2016 --to 2026
```

- The trip downloader resumes partial files. `--only FILENAME ...` limits a run to named archives.
- The station downloader defaults to 2016–2020. The 2021–2026 files (18.32 GB) passed size, Parquet marker, metadata and SHA-256 checks.
- [`DATA_DOWNLOAD_STATUS.md`](DATA_DOWNLOAD_STATUS.md) is a dated snapshot of what was downloaded. Refresh it after new downloads.
- The Open Bus station snapshots (March 2015 – November 2018, 45 files) were downloaded by hand from [The Open Bus](https://www.theopenbus.com/raw-data.html). No script in this repository downloads them. [History entry 025](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/025-04-data-collection.md) describes the procedure and checks, and `reports/open_bus_station_archive.json` lists the files.

### 2. Spark exploration

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.eda --stage all --threads 12 --memory 28g
PYTHONPATH=src .venv/bin/python -m citibike_spark.presentation
PYTHONPATH=src .venv/bin/python -m citibike_spark.open_bus          # Open Bus station-hours (EXP-007)
```

- `all` runs, in order: station profiles, station summary, trip profiles, trip summary and diagnostics. Run one with `--stage stations`, `station-summary`, `trips`, `trip-summary` or `diagnostics`.
- Finished stages are cached and reused; incomplete years are rebuilt. `--years` limits the raw-file stages for development runs. A full report needs all 11 station years and all 26 trip geography/year groups.
- Outputs go to the ignored `data/interim/spark_eda/`; raw files are never changed. `presentation` writes the bounded summaries in `reports/spark_eda/`.

### 3. Rebalancing screen (exploratory)

These stages look for station inventory changes that recorded trips cannot explain, which are likely truck rebalancing (EXP-002, EXP-003). Their results are **not** used in the training data.

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.rebalancing               # one-week pilot, July 2025
PYTHONPATH=src .venv/bin/python -m citibike_spark.rebalancing_history       # every annual station file
PYTHONPATH=src .venv/bin/python -m citibike_spark.rebalancing_legacy        # trajectory gaps in older bike-ID archives
PYTHONPATH=src .venv/bin/python -m citibike_spark.rebalancing_supplements   # supplemental snapshots
PYTHONPATH=src .venv/bin/python -m citibike_spark.verify_rebalancing        # independent reconciliation
```

`notebooks/rebalancing.ipynb` compares the candidates with Citi Bike's official monthly totals.

### 4. Training datasets

One row is one station and target hour for one midnight forecast. Station ID is a key only, never a model input. The 17 inputs are: target hour, day of week, weekend flag, month, distances to holidays and to small, medium, large and summer school breaks, and the mean and variance of the same station's departures and arrivals at the same weekday and hour over the previous four weeks. Targets are the hour's departures and arrivals.

| Version | What changed | Command |
|---|---|---|
| v001 | Built from trips and status: 65,600,025 rows, 1,366 dates. Time split: 2023–2024 train, 2025 validation, Jan 1 – Sep 27 2026 test | `python -m citibike_spark.training_data --output data/processed/training_data/v001` |
| v002 | Whole dates assigned at random (seed 42, 70/15/15) | `python -m citibike_spark.random_split data/processed/training_data/v001 data/processed/training_data/v002` |
| v003 | v002 with revised calendar inputs | no command: rebuilt from the v001 annual stages with the v002 date allocation by the Python steps in EXP-008 |
| v004 | v003 without the date and UTC timestamp columns | `python -m citibike_spark.training_export data/processed/training_data/v003 data/processed/training_data/v004` |
| v005 | Only rows with known departure and arrival counts: 63,787,869 rows | same as v004 plus `--known-targets-only`, output `v005` |
| v006 | v005 rows rebuilt in Spark, with the date kept as a grouping key and train-only normalization statistics | `python -m citibike_spark.spark_gpu prepare` |

Prefix each command with `PYTHONPATH=src .venv/bin/`.

- **Current split (v002 onward):** whole forecast dates are assigned at random. v006 has 44,618,527 train rows, 9,494,606 validation rows (204 dates) and 9,674,736 test rows (206 dates). Because dates are mixed, a training row's history can use counts from a validation or test date. Results measure performance within 2023–2026, not forward in time; v001 keeps the time-ordered split for that.
- **Calendar inputs:** a zero in a `days_until_next_*` input means the holiday or break is on that day. The summer distance is missing when the curated calendar has no later summer break.
- **Known limit:** the history uses trips as recorded in the public monthly archives. Their publication delay means these counts may not have been known at midnight. The dataset is therefore retrospective (CHK-003 is open). Details are in the [data preparation record](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/023-06-data-preparation.md).

### 5. Spark pipeline with GPU training (current)

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.spark_gpu prepare                    # Spark: v006 + train statistics
PYTHONPATH=src .venv/bin/python -m citibike_spark.spark_gpu train-nn                   # TorchDistributor on the GPU
PYTHONPATH=src .venv/bin/python -m citibike_spark.spark_gpu train-xgb                  # xgboost.spark, device="cuda"
PYTHONPATH=src .venv/bin/python -m citibike_spark.spark_gpu score --split validation
```

- **`prepare`** rebuilds the v005 rows from v003 in Spark, checks the counts and totals against the v005 manifest, computes the normalization statistics, and writes shuffled Parquet shards to `data/processed/training_data/v006`.
- **`train-nn`** gives the GPU to PyTorch through `TorchDistributor` (`local_mode=True`, `use_gpu=True`) and Spark's GPU discovery script `src/citibike_spark/gpu_discovery.sh`. The training process streams the shards into GPU memory (about 3.5 GB) and trains three Track A seeds and one Track B network.
- **`train-xgb`** trains Poisson XGBoost boosters with `xgboost.spark` on the GPU.
- **`score`** runs the networks on the GPU with Spark `predict_batch_udf`. It writes per-row predictions to `data/processed/predictions/v006`, and metrics with 95% date-resampled intervals to `reports/modeling/spark_gpu/`.
- **Test split:** `score --split test` refuses to run unless `reports/modeling/spark_gpu/test_preregistration.json` lists the same candidates and you pass `--unseal-test`.

### 6. Feature importance

Every stage reads only the validation split. Reports and figures are written to `reports/modeling/feature_importance/`.

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_importance permutation   # EXP-037 marginal permutation
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_importance xgboost       # EXP-037 gain and TreeSHAP
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_importance conditional   # EXP-038 conditional permutation
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_loco train-nn            # EXP-039 drop-group retraining
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_loco train-xgb
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_loco score
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_effects ale              # EXP-040 accumulated local effects
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_effects interactions     # EXP-040 XGBoost SHAP interactions
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_sage                     # EXP-041 SAGE
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_importance regimes       # EXP-042 by regime, across models
PYTHONPATH=src .venv/bin/python -m citibike_spark.importance_figures               # figures from the reports
```

- Run the GPU stages one at a time. They take from 15 seconds (`interactions`) to about 20 minutes (`feature_loco train-nn`).
- The permutation stages and `feature_loco score` cache finished passes under `data/interim/spark_eda/feature_importance_cells/` and resume after an interruption. Delete a cache file to force a full rerun.
- These stages score XGBoost and the networks in separate Spark jobs and start Python workers without Spark's fork daemon. Both changes avoid a hang seen when the two prediction UDFs ran in one task (EXP-042).
- `methods_survey.md` lists the methods from the literature that were considered and which were run.
- The combined results are in [evaluation entry 043](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/043-08-evaluation.md).

### 7. Spark runtime benchmarks

CPU-only Spark experiments that measure how the pipeline behaves as data and resources change (EXP-043, EXP-044). They read only the v006 train split — the first k of its 64 hash-shuffled shards, so every subset is a uniform row mix — and write reports to `reports/spark_bench/`.

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.spark_bench scaling      # EXP-043
PYTHONPATH=src .venv/bin/python -m citibike_spark.spark_bench partitions   # EXP-044
```

- **Jobs** (mirroring the pipeline's shapes): `scan` reads the selected shards and sums the two target columns; `aggregate` is a station × hour groupBy with six aggregates; `shuffle_write` is the exact v006 export step (hash-ordered repartition, sort, Parquet write).
- Each configuration runs one unmeasured warmup and three measured runs. Wall time comes from `perf_counter`; task counts, shuffle bytes, spill and per-task run times are parsed from the session event log (written uncompressed under the Spark cache directory, outside the repository). Reports are incremental: a rerun skips configurations already recorded.
- Findings: the export write scales near-linearly with rows (16.7 s at the full 44.6M rows, 4.56 GB shuffle); aggregation absorbs row growth through partial aggregation; scans are overhead-bound at warm cache; 8–16 of the 24 threads capture most of the speedup. The shuffle-partition setting is second-order (flat from 12 to 96, AQE coalesces 192 to 25 tasks), while the export shard count matters: 128 shards are slower and 256 (above Spark's bypass-merge writer threshold of 200) are about three times faster than the default 64. No run spilled.

### 8. Earlier standalone experiments (prior evidence)

These runs used standalone PyTorch, XGBoost and scikit-learn outside Spark (EXP-010 to EXP-031). They are kept as evidence but are **not** Spark pipelines, and new full-scale work must use steps 5 and 6. The commands below are the ones that produced the committed reports, with one difference. The EXP-010 and EXP-016/017 reports also contain a standalone Poisson regression that was retired on 2026-12-04 (commit `03c6db9`, [history entry 039](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/039-08-evaluation.md)). The current `model_grid` and `full_grid` code fits XGBoost and the networks only. To reproduce those two reports exactly, check out the commit that wrote them (`16f619f` and `d0716db`).

```bash
# EXP-010: six input representations x XGBoost, a small network (and the retired Poisson model), 100k/30k-row sample
PYTHONPATH=src .venv/bin/python -m citibike_spark.model_grid \
  data/processed/training_data/v004 reports/modeling/retrospective_grid.json

# EXP-012: shortlisted XGBoost and network on all v005 training rows
PYTHONPATH=src .venv/bin/python -m citibike_spark.full_training \
  data/processed/training_data/v005 data/processed/models/v005-full \
  reports/modeling/v005_full_training.json
# EXP-013: same, network only, three 64-unit layers
#   add --neural-only --hidden-widths 64 64 64 with data/processed/models/v005-nn-64-64-64
#   and reports/modeling/v005_nn_64_64_64.json

# EXP-016/017: reduced representations at full scale (resumes finished runs; --reductions for a subset)
PYTHONPATH=src .venv/bin/python -m citibike_spark.full_grid \
  data/processed/training_data/v005 data/processed/models/v005-completed-grid \
  reports/modeling/v005_missing_grid.json

# EXP-018 to EXP-031: neural network investigation, suites branch1 to branch4
PYTHONPATH=src .venv/bin/python -m citibike_spark.nn_train --suite branch4 \
  --dataset data/processed/training_data/v005 \
  --models-dir data/processed/models/v005-nn-investigation \
  --report reports/modeling/nn_investigation/branch4_sae_ensemble.json
```

`model_grid` uses CUDA when available (`--device cpu` forces the CPU). Each report gives validation errors and the model-minus-baseline MAE for all hours and for observed empty and full hours; a negative difference favors the model.

## Verification

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
.venv/bin/ruff check --config .dskit/quality/ruff.toml src tests notebooks
.venv/bin/ruff format --check --config .dskit/quality/ruff.toml src tests notebooks
```

The tests start small local Spark sessions and run on the CPU.

## Study records

The study lives in `.dskit/studies/001-day-ahead-station-rebalancing-forecast/`:

| File | What it holds |
|---|---|
| `HANDOFF.md` | Current state, blockers and the exact next action |
| `work/plan.md` | Work items and their evidence |
| `work/checks.md` | Evidence gates (CHK-001 to CHK-008) |
| `experiments/registry.md` | One row per experiment, EXP-001 to EXP-042; each has its own record |
| `artifacts/manifest.md` | Fingerprinted data and report artifacts |
| `history/` | Numbered methodology entries, in order; later entries supersede earlier ones |

Project-wide rules are in `.dskit/memory/principles.md`, including the Spark and GPU requirements and the leakage rule. Ideas that are not approved work are in `.dskit/thoughts/backlog.md`.

## Data sources

Review each source's current terms and credit requirements before reuse.

- **Citi Bike trip data:** <https://s3.amazonaws.com/tripdata/index.html> (NYC and Jersey City archives, 2013–2026).
- **Station status archive:** [Ethan Rosenthal / Kaggle](https://www.kaggle.com/datasets/rosenthal/citi-bike-stations), annual files 2016–2026. The 2026 file ends September 27.
- **The Open Bus station snapshots:** <https://www.theopenbus.com/raw-data.html>, March 2015 – November 2018. The source asks to be credited.
- **Supplemental March 2024 station status:** NYC Comptroller's [`citi-bike-gbfs` sample-data branch](https://github.com/NYCComptroller/citi-bike-gbfs/tree/sample-data).
- **Calendars:** OPM federal holiday schedules and NYC Public Schools calendars; sources and fingerprints are in `reports/spark_eda/forecast_calendar_sources.json`.
- **Also checked:** [Max Halford's monthly archive](https://github.com/MaxHalford/bike-sharing-history/blob/main/ARCHIVES.md) has later 2026 data. Only an October sample was checked; it is not used.

Source coverage and provenance are recorded in [data requirements](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/015-03-data-requirements.md) and [data collection](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/018-04-data-collection.md). Observed station-hour coverage has gaps; downloaded files do not mean complete history.

