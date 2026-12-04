<!-- History entry: 040; IBM step: 07; Created: 2026-12-04T17:50:13+00:00; Reason: Investigate neural network underperformance and test optimization, feature, architecture, and loss improvements -->

# 07 — Modeling: Day-ahead station rebalancing forecast

Status: Completed

Modeling includes statistical analysis, forecasting, optimization, experiments,
and machine learning when appropriate. It does not assume a predictive model.

## Modeling Plan

- Baseline or comparison: Four-week historical average on all 9,494,606 `v005` validation rows (`1.35886` mean MAE, `2.67865` mean RMSE, `1.56778` empty MAE, `1.68789` full MAE, `-0.03065` mean bias). Prior reference models: unreduced XGBoost (`EXP-012`: `1.35515` MAE, `2.59223` RMSE), unreduced Neural 64–32 (`EXP-012`: `1.38104` MAE, `2.60991` RMSE, `+0.11139` bias), and SAE Neural 64–32 (`EXP-016`: `1.36025` MAE, `2.61565` RMSE, `-0.04793` bias).
- Candidate methods and rationale: Diagnose and fix five observed bottlenecks across four staged Git branches using strictly the 17 `FEATURES` (except the explicit `EXP-029` 19-feature ablation) without `station_id` or target-hour outcome inputs:
  - Track A (mean-calibrated count likelihoods): `exp/nn-training-and-features` (`EXP-018`–`EXP-020`: cosine LR, gradient clipping, best-validation checkpointing, log-link Poisson, missingness flags, `log1p` scaling, zero flags, calendar embeddings, wider `256-128-64` Normalized MLP); `exp/nn-residual-tabular-arch` (`EXP-021`–`EXP-023`: log-rate residual anchor over 4-week history with Tabular ResNet, Periodic Numerical Embeddings PLR, and DCN-v2); `exp/nn-loss-and-distribution` (`EXP-024` NB NLL, `EXP-025` ZINB NLL); `exp/nn-hybrid-sae-and-ensemble` (`EXP-028` joint end-to-end SAE bottleneck, `EXP-029` 19-feature ablation, `EXP-030` 3-seed stability/ensemble).
  - Track B (MAE/median-optimized models): exact discrete distributional median decoding (`poisson_exact_median`, `nb_exact_median`, `zinb_exact_median`), direct count-space residual L1 (`EXP-026`), SmoothL1 (`beta=0.5, 2.0`, `EXP-027`), 19-feature L1 ablation (`EXP-029`), and 3-seed L1 stability/ensemble (`EXP-030`). Track A and Track B are reported separately to keep MAE vs RMSE vs bias tradeoffs transparent.
- Fixed measures and acceptance rules: Primary `mean_mae` across departures and arrivals and `mae_delta_vs_four_week`; secondary `mean_rmse`, per-target `mae`/`rmse`/`bias`, observed `empty` and `full` subsets, plus diagnostic validation slices (`history_nan`, `history_zero`, `var_nan`, `holiday`, `night_0_5`, `rush_hr`). Note: validation-epoch checkpoint selection uses `split=validation` while `split=test` (9,674,736 rows) stays strictly sealed and unread.
- Search scope and stopping rule: Fixed 13-experiment budget (`EXP-018`–`EXP-030`) across 4 branches (`batch_size=16384`, 15 epochs in Branch 1, 20 epochs in Branches 2–4, `AdamW` with cosine LR decay and `clip_grad_norm_(5.0)`). Stop or re-plan if any run exceeds 5 minutes, hits CUDA OOM, yields `NaN`/`inf` loss, or Branch 1 fails to close the gap to `1.35886`.
- Seed/repetition policy: Seed `42` for all single-run ablations (`EXP-018`–`EXP-029`), and seeds `(42, 123, 777)` for 3-seed stability (`mean ± std`) and ensemble evaluation on the top 17-feature Track A and Track B neural architectures (`EXP-030`).

### Modeling Plan Revision (2026-12-04, after Branch 1)

Branch 1 (`EXP-018`–`EXP-020`) revealed that `v005` contains only **956 unique calendar-date signatures** across 44.6M training rows and **204** across 9.5M validation rows. As a result, `EXP-019` (`64-32` `NormalizedMLP`) peaked at **epoch 1** (`1.35149` MAE, `val_loss=1.54825`, beating both the four-week average and XGBoost) and then memorized training dates from epoch 2 onward, while unregularized `256-128-64` (`EXP-020`) overfit within epoch 1. Before launching Branches 2–4:

- Replace raw unbounded `log1p(days_*)` inputs in Branches 2–4 with a **Two-Tower Date-Safe Frontend (`DateSafeFeatureFrontend`)**:
  - Station-hour stream: 8 standardized history/interaction features + hour/day-of-week embeddings + smooth seasonal month harmonics (`sin/cos` 1st and 2nd harmonics, no discrete month embedding) + missingness/zero/holiday flags, feeding a 128-wide 3-block Pre-Norm ResNet (`Dropout(0.10)`, `weight_decay=1e-4`).
  - Bounded-proximity calendar stream: `exp(-d / 2.0)` and `exp(-d / 7.0)` kernels over the 9 `days_*` distances (`NaN -> 0`), 5 active-break/holiday flags, `isnan(days_until_next_summer_break)`, `is_weekend`, and hour `sin/cos` (`27` dims total), perturbed with Gaussian jitter (`0.02`) during training and passed through a regularized `CalendarTower` (`32` hidden units, `Dropout(0.25)`, `weight_decay=1e-2`, zero-initialized output).
- Train Branches 2–4 for **8 epochs** with **half-epoch validation checks** (`16` checkpoints per run, `CosineAnnealingLR(T_max=16, eta_min=1e-5)` stepped per half-epoch). Fast (~50–80s/model) and catches any early optimum cleanly.
- **Branch 3–4 refinement (after Branch 2 `zero_cal=True` probe):** In `EXP-021..023`, zeroing `CalendarTower` post-hoc lowered `EXP-023` validation NLL (`1.54838 -> 1.54733`) and MAE (`1.35575 -> 1.34599`), proving the 32-unit nonlinear `CalendarTower` over 18 kernels still caused `±0.048` bias oscillations. For Branches 3–4 (`EXP-024`–`EXP-031`), fix the winning `dcn_resnet` backbone (`width=128`, `num_blocks=3`, `dropout=0.10`), switch to `calendar_mode="linear_5flag"` (10 weights total over the 5 active holiday/break flags with `calendar_wd=1e-1`) and `month_harmonics=1`, and use `lr=1e-3`, `epochs=5`, `evals_per_epoch=2` (`10` checkpoints). Scope updated to `EXP-018` through `EXP-031`.

## Reproducibility Record

- Analysis entry point or procedure: `PYTHONPATH=src .venv/bin/python -m citibike_spark.nn_train --suite <branch1|branch2|branch3|branch4>` using shared loader/scoring helpers in `src/citibike_spark/nn_eval.py` and architectures/losses in `src/citibike_spark/nn_models.py`; best-validation weights saved to `data/processed/models/v005-nn-investigation/<exp_id>/model.pt` and reloaded via `torch.load(..., weights_only=True)` before scoring.
- Parameters/configuration: `batch_size=16384`, FP32 tensors with `torch.set_float32_matmul_precision("high")` (TF32), train-only feature statistics fit inside `model.forward(raw_x)`, and all extra-column / split-isolation checks enforced in `load_development_arrays`.
- Analytical environment: Local RTX 5070 Ti (16 GB VRAM), `.venv` Python environment (`torch 2.15.0`, `numpy 2.5.5`, `pyarrow 26.0.1`, `scikit-learn 1.9.1`).
- Prepared data version: `data/processed/training_data/v005` (`manifest_sha256`: `753092c821aab4dfbb37218a7ae4b142d85b1a32e59a46c54da7ffdfee90260a`, 44,618,527 train rows, 9,494,606 validation rows; test split sealed).
- Result and artifact locations: JSON reports under `reports/modeling/nn_investigation/` (`branch1_training_features.json`, `branch2_residual_arch.json`, `branch3_loss_distribution.json`, `branch4_sae_ensemble.json`) and local checkpoints under ignored `data/processed/models/v005-nn-investigation/`.

## Experiment Registry

The canonical append-only ledger is `experiments/registry.md`. Create each
attempt with `dskit experiment "<title>"`, complete its `EXP-NNN.md` record, and
reference its ID here. Do not duplicate full run records in this artifact.

Experiment IDs in scope: EXP-018 through EXP-031 (across branches `exp/nn-training-and-features`, `exp/nn-residual-tabular-arch`, `exp/nn-loss-and-distribution`, `exp/nn-hybrid-sae-and-ensemble`).

## Modeling Synthesis

- Attempts compared: 14 experimental configurations across `EXP-018` through `EXP-031` (spanning 4 Git branches: `exp/nn-training-and-features`, `exp/nn-residual-tabular-arch`, `exp/nn-loss-and-distribution`, `exp/nn-hybrid-sae-and-ensemble`) compared on all 9,494,606 `v005` validation rows against the four-week historical average (`1.35886` MAE, `2.67865` RMSE), `EXP-012` XGBoost (`1.35515` MAE, `2.59223` RMSE), and prior `EXP-012`/`EXP-016` neural runs (`1.38104`/`1.36025` MAE).
- Selection rationale: Separated mean-calibrated count likelihoods (Track A) from median/MAE-optimized predictions (Track B). In Track A (`17` features), removing calendar distance fingerprinting (`linear_5flag` + `month_harmonics=1`) on `dcn_resnet` (`EXP-024`) improved single-seed Poisson MAE to `1.35109` (`2.58989` RMSE, `+0.01288` bias); joint 8-dim SAE bottlenecking (`EXP-029`) reached `1.34812` MAE (`2.58647` RMSE); and a 3-seed Poisson `dcn_resnet` ensemble (`EXP-031-trackA`) led Track A overall at `1.34738` MAE (`-0.01149` vs. baseline, `-0.00777` vs. XGBoost), `2.58295` RMSE, and `+0.00006` bias. In Track B (`17` features), Negative Binomial exact discrete median decoding (`EXP-025`, `nb_exact_median`) led at `1.26938` MAE (`-0.08948` vs. baseline), while the 3-seed direct-L1 ensemble (`EXP-031-l1`) scored `1.27693` MAE (`2.61529` RMSE).
- Failed or unfavorable attempts: `EXP-020` (`256-128-64` MLP, `1.36966` MAE) overfit the 956 unique training calendar signatures within epoch 1. `EXP-021`–`EXP-023` with the 32-unit nonlinear `CalendarTower` over 18 exponential distance kernels (`1.35679`, `1.35802`, `1.35576` MAE) peaked at `step 0.50` with `+/-0.048` validation bias swings before `calendar_mode="linear_5flag"` resolved the drift.
- Deviations from the modeling plan: Added the Branch 2 `zero_cal=True` diagnostic check, replaced the 256-wide 20-epoch Branch 2 setup with `DateSafeTwoTowerModel` (width `128`, `8` epochs, half-epoch validation), simplified Branch 3–4 to `calendar_mode="linear_5flag"` and `month_harmonics=1` (`5` epochs, `lr=1e-3`), and renumbered the clean Poisson control into Branch 3 so final experiment IDs span `EXP-018` through `EXP-031`.
