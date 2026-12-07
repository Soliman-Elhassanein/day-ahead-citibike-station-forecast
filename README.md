# Citi Bike Station-Hour Forecast

Course project to forecast hourly departures and arrivals for Citi Bike
stations from New York midnight. The preparation pipeline also records whether
an observed station hour reached zero available bikes or zero free docks. Those
flags are evaluation fields. Forecasts are for coursework.

The large-data exploration uses **Apache Spark / PySpark** for full scans, parsing, quality checks, joins, hourly aggregation and coverage diagnostics. The notebooks display bounded aggregates; raw tables remain in Spark. This is local Spark execution on one machine, with no cloud deployment.

## Project contents

- `download_citibike.py` lists and downloads all listed NYC and `JC-` trip
  archives from Citi Bike's public S3 bucket. Downloads run four at a time by
  default and resume partial files.
- `download_station_status.py` downloads the station status archive used in the
  project.
- `src/citibike_spark/` contains the reusable Spark ingestion and exploration code.
- `notebooks/citibike.ipynb` explores all downloaded 2013–2026 trip records, with NYC and Jersey City separate.
- `notebooks/station_status.ipynb` explores the 2016–2026 annual station archive and separate supplemental sources.
- `notebooks/rebalancing.ipynb` compares candidate bike additions and removals across the available history with official monthly totals.
- `reports/spark_eda/` holds the bounded, reproducible exploration evidence and figures.
- `.dskit/` records the study plan, decisions, evidence, and handoff.

Read the [expanded-data exploration report](reports/spark_eda/README.md) for measured coverage, missingness, outcomes and limitations.

## Setup and Spark exploration

Use Python 3.11 or newer (tested here with 3.14.8):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
PYTHONPATH=src .venv/bin/python -m citibike_spark.bootstrap
```

The bootstrap installs a checksum-pinned Eclipse Temurin Java 21 runtime under ignored `data/tools/`; it does not change system Java. The exact release and checksum are in `spark-runtime.json`. Spark is pinned to 4.3.0 and pandas to 2.3.3 for compatibility with Spark's current pandas integration. See the [official Spark installation requirements](https://spark.apache.org/docs/4.3.0/api/python/getting_started/install.html).

Run the full exploration after downloading the raw data:

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.eda --stage all --threads 12 --memory 28g
PYTHONPATH=src .venv/bin/python -m citibike_spark.presentation
```

`all` runs source profiling, station summaries, trip profiles, trip/status matching and supplementary diagnostics. You can resume individual stages with `--stage stations`, `station-summary`, `trips`, `trip-summary` or `diagnostics`. Matching successful caches are reused; incomplete years are rebuilt. `--years` bounds the annual raw-file profiling stages for development; a published full report requires all eleven station years and all 26 trip geography/year groups.

The defaults were selected for a 62 GiB RAM / 24 logical CPU machine. Lower `--threads` and `--memory` for smaller machines. Run full stages sequentially unless the combined memory budget is known. Extraction and Spark products are stored under ignored `data/interim/spark_eda/`; raw source files are preserved. Temporary shuffle uses `~/.cache/citibike-spark/shuffle` on the native Linux filesystem to avoid NTFS contention. Override it with `CITIBIKE_SPARK_LOCAL_DIR` on other machines/clusters. Keep several hundred GB free for extracted CSVs and Parquet products, plus room on the shuffle filesystem.

For verification:

```bash
.venv/bin/pip install -r requirements-dev.txt
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
.venv/bin/ruff check --config .dskit/quality/ruff.toml src tests notebooks
.venv/bin/ruff format --check --config .dskit/quality/ruff.toml src tests notebooks
```

Download the Citi Bike trip archives:

```bash
.venv/bin/python download_citibike.py --list
.venv/bin/python download_citibike.py
```

The downloader saves archives under `data/raw/`. Re-run it to resume an
interrupted download. The raw archives, derived data, virtual environment, and
local caches are excluded from Git; users must download the data separately.

Start Jupyter Lab with:

```bash
.venv/bin/jupyter lab
```

## Retrospective station-hour dataset

After Spark exploration has built the normalized trip and station-hour inputs,
run:

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.training_data \
  --output data/processed/training_data/v001
```

The builder resumes from completed annual stages beside the destination. It
checks the written dataset before publishing one Snappy Parquet directory with
`split=train`, `split=validation`, and `split=test`. The manifest holds the
schema, split checks, and source and calendar fingerprints. For a small July
2024 development run, add `--development` and use an unused output path.

The most recent four matching weeks use recorded trips. Public archive
publication timing does not establish whether those trips were known at
midnight. See the [data preparation record](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/023-06-data-preparation.md) for the coverage rule and split dates.

Version 002 assigns whole New York forecast dates at random, with seed 42
and a 70% / 15% / 15% target by date. It reuses all rows from version 001:

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.random_split \
  data/processed/training_data/v001 data/processed/training_data/v002
```

The version 002 manifest holds the exact date assignments. Its split is for
random-date retrospective testing. A training row's historical features can
reuse trip counts from a date assigned to validation or test. Version 001
retains the chronological split for forward-in-time evaluation.

Version 003 uses the same random-date allocation with updated calendar
features. A zero in `days_until_next_holiday` marks a federal holiday. A zero
in `days_until_next_summer_break` marks a day during summer break. The summer
distance is null when the curated calendar has no later summer break.

Version 004 drops the New York forecast date and both UTC timestamp columns
from the Parquet rows. Use version 003 when joining back to a specific
station-hour. To recreate the training export from version 003, run

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.training_export \
  data/processed/training_data/v003 data/processed/training_data/v004
```

Version 005 keeps rows with known departure and arrival counts across all
three splits. Zero counts and gaps in input features remain valid.

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.training_export \
  data/processed/training_data/v003 data/processed/training_data/v005 \
  --known-targets-only
```

## Count forecast experiments

Install the modeling dependencies and run the validation grid.

```bash
uv pip install --python .venv/bin/python -r requirements-modeling.txt
PYTHONPATH=src .venv/bin/python -m citibike_spark.model_grid \
  data/processed/training_data/v005 reports/modeling/history_comparison_sample.json
```

The grid crosses six feature representations (none, PCA, AE, VAE, DAE,
and sparse AE) with XGBoost and a feed-forward neural network. Defaults
sample 100,000 training and 30,000 validation rows with
known trip counts and use CUDA when available. Use `--device cpu` to run
on CPU. The four-week historical average is the baseline. Each report gives
the validation errors and the model-minus-baseline MAE for all hours and
for observed empty and full hours. A negative difference favors the model.

Train the shortlisted XGBoost and neural network using all labeled v005
training rows and a CUDA GPU. The command saves fitted weights and scores
the entire validation split.

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.full_training \
  data/processed/training_data/v005 data/processed/models/v005-history-full \
  reports/modeling/v005_history_full.json
```

For a neural-only run, choose new output paths and pass
`--neural-only --hidden-widths 64 64 64` for three 64-neuron hidden layers.

To compare reduced representations at full scale, run XGBoost and both
neural architectures on each of the five representations.

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.full_grid \
  data/processed/training_data/v005 data/processed/models/v005-history-grid \
  reports/modeling/v005_history_grid.json
```

The grid can reuse completed representation runs in the model directory.
Pass `--reductions` followed by the desired names for a subset run.

To reproduce the neural network investigation suites (`branch1` through `branch4`) on `v005` while keeping `split=test` sealed:

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.nn_train \
  --suite branch4 \
  --dataset data/processed/training_data/v005 \
  --models-dir data/processed/models/v005-nn-investigation \
  --report reports/modeling/nn_investigation/branch4_sae_ensemble.json
```

Pass `--suite branch1`, `branch2`, `branch3`, or `branch4`. Reports land under `reports/modeling/nn_investigation/`.

### Spark pipeline with GPU training

The current pipeline runs every full-scale stage through Spark and trains
on the local NVIDIA GPU. Run the four stages in order:

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.spark_gpu prepare    # Spark: dataset v006 + train statistics
PYTHONPATH=src .venv/bin/python -m citibike_spark.spark_gpu train-nn   # TorchDistributor, GPU
PYTHONPATH=src .venv/bin/python -m citibike_spark.spark_gpu train-xgb  # xgboost.spark, device=cuda
PYTHONPATH=src .venv/bin/python -m citibike_spark.spark_gpu score --split validation
```

- **`prepare`** rebuilds the v005 rows from v003 and keeps the New York
  date only as a grouping key, never as a model input. It also computes
  the normalization statistics in Spark, then writes shuffled Parquet
  shards to `data/processed/training_data/v006`.
- **`train-nn`** passes the GPU to PyTorch through
  `spark.driver.resource.gpu.discoveryScript`
  (`src/citibike_spark/gpu_discovery.sh`). The training process streams
  the shards into GPU memory.
- **`score`** uses Spark `predict_batch_udf` with the models on the GPU.
  It writes per-row predictions to `data/processed/predictions/v006` and
  writes metrics with 95% intervals to `reports/modeling/spark_gpu/`. The
  intervals come from resampling whole forecast dates.
- **Test split:** `score --split test` refuses to run unless
  `reports/modeling/spark_gpu/test_preregistration.json` lists the same
  candidates and you pass `--unseal-test`.

### Feature importance

Measure which inputs the shortlisted Spark-trained models use (validation
split only):

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_importance permutation
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_importance xgboost
```

`permutation` shuffles each feature, and each group of related features,
across all validation rows in Spark, rescores on the GPU, and reports the MAE
rise with date-clustered 95% intervals. `xgboost` reports booster gain and
mean |TreeSHAP| over the full split. Reports land in
`reports/modeling/feature_importance/`.

Further methods (EXP-038 to EXP-042), chosen from the literature survey in
`reports/modeling/feature_importance/methods_survey.md`:

```bash
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_importance conditional  # conditional permutation
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_importance regimes      # by regime, across models
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_effects ale             # accumulated local effects
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_effects interactions    # XGBoost SHAP interactions
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_sage                    # SAGE
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_loco train-nn           # drop-group retraining
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_loco train-xgb
PYTHONPATH=src .venv/bin/python -m citibike_spark.feature_loco score
PYTHONPATH=src .venv/bin/python -m citibike_spark.importance_figures              # figures from the reports
```

Run the stages one at a time; each needs about 9 GB of free GPU memory. The
permutation-based stages cache finished passes under `data/interim/` and
resume after an interruption. The summary is in
`.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/043-08-evaluation.md`.

## Data sources

- Citi Bike trip data: <https://s3.amazonaws.com/tripdata/index.html>
- Station status archive: [Ethan Rosenthal / Kaggle](https://www.kaggle.com/datasets/rosenthal/citi-bike-stations), annual files 2016–2026. All eleven files are downloaded locally; the available 2026 file ends September 27 by footer statistics.
- Supplemental March 2024 station status: NYC Comptroller's
  [`citi-bike-gbfs` sample-data branch](https://github.com/NYCComptroller/citi-bike-gbfs/tree/sample-data)

Review each source's current terms and attribution requirements before reuse.

See [`DATA_DOWNLOAD_STATUS.md`](DATA_DOWNLOAD_STATUS.md) for the archive-by-archive
download inventory. It is a timestamped snapshot; refresh it after any future
authorized downloads. The downloader's `--only FILENAME ...` option limits a run
to explicitly named archives.

The [Spark processing decision](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/019-02-analytic-approach.md) records the owner's processing requirement; setup and execution details are above.

The study's [data requirements and API endpoints](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/015-03-data-requirements.md)
and [collection coverage and provenance](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/018-04-data-collection.md)
are documented in the DataScienceKit records.

The station downloader defaults to 2016–2020. The six later annual files (18.32 GB) are now complete locally. To reproduce that download:

```bash
.venv/bin/python download_station_status.py --from 2021 --to 2026
```

The six later files passed size, Parquet marker and metadata checks, and full-file SHA-256 fingerprints are recorded. The Spark exploration report measures observed station-hour completeness; source availability does not imply uninterrupted history. [Max Halford's monthly archive](https://github.com/MaxHalford/bike-sharing-history/blob/main/ARCHIVES.md) also offers later 2026 data, with an October sample checked separately.
