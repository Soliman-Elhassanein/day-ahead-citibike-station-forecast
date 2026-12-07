# Modeling reports

Each file comes from one experiment; the experiment records in `.dskit/studies/001-day-ahead-station-rebalancing-forecast/experiments/` explain how it was made. No report here reads the test split.

## Current: Spark pipeline with GPU training

| Path | Experiment | Contents |
|---|---|---|
| `spark_gpu/prepare.log` | EXP-032 | Build log for dataset v006 |
| `spark_gpu/exp034_torchdistributor_training.json`, `exp034_train.log`, `exp034_gpu_samples.csv` | EXP-034 | Network training via TorchDistributor, with GPU-use samples |
| `spark_gpu/exp035_xgboost_spark_training.json`, `exp035_train.log`, `exp035_gpu_samples.csv` | EXP-035 | XGBoost training via `xgboost.spark` |
| `spark_gpu/score_validation.json`, `score_validation_per_date.json`, `score_validation.log` | EXP-033 to EXP-035 | Validation metrics with date-resampled intervals, and per-date error sums |
| `spark_gpu/test_preregistration.json` | EXP-036 | The pre-registered test rule; the test split stays sealed |
| `feature_importance/` | EXP-037 to EXP-042 | Feature importance; see its [README](feature_importance/README.md) |

## Earlier standalone runs (prior evidence, not Spark pipelines)

| Path | Experiment | Contents |
|---|---|---|
| `retrospective_grid.json` | EXP-010 | Six input representations × three models (XGBoost, network, Poisson regression) on a 100k/30k-row v004 sample |
| `v005_full_training.json` | EXP-012 | XGBoost and a 64–32 network on all v005 training rows |
| `v005_nn_64_64_64.json` | EXP-013 | A 64–64–64 network on all v005 training rows |
| `v005_missing_grid.json` | EXP-016, EXP-017 (EXP-014 and EXP-015 were failed attempts) | Reduced representations at full scale, including the Poisson regression |
| `nn_investigation/branch1_training_features.json` | EXP-018 to EXP-020 | Training schedule, input engineering and a wider network |
| `nn_investigation/branch2_residual_arch.json` | EXP-021 to EXP-023 | Residual architectures |
| `nn_investigation/branch3_loss_distribution.json` | EXP-024 to EXP-028 | Loss functions and count distributions |
| `nn_investigation/branch4_sae_ensemble.json` | EXP-029 to EXP-031 | Joint sparse autoencoder, 19 inputs, three-seed ensembles (re-scores EXP-024 and EXP-027 as references) |

The Poisson regression in `retrospective_grid.json` and `v005_missing_grid.json` was retired on 2026-12-04 (history entry 039). The current `model_grid` and `full_grid` code no longer fits it; the commits that wrote these reports are `16f619f` and `d0716db`.
