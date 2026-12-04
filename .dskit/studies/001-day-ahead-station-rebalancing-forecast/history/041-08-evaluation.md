<!-- History entry: 041; IBM step: 08; Created: 2026-12-04T18:30:28+00:00; Reason: Evaluate neural network investigation experiments EXP-018 through EXP-031 against four-week baseline and XGBoost -->

# 08 — Evaluation: Day-ahead station rebalancing forecast

Status: Completed

All experiments in this evaluation used all **44,618,527 labeled training rows** and all **9,494,606 validation rows** of `data/processed/training_data/v005` (`manifest_sha256`: `753092c821aab4dfbb37218a7ae4b142d85b1a32e59a46c54da7ffdfee90260a`). The **9,674,736-row `test` split remained strictly sealed and unread** across every run and diagnostic check.

## Diagnosed Root Causes of Prior Neural Underperformance

Diagnostic decomposition of the prior models (`EXP-012` and `EXP-016`) exposed six concrete causes:

1. **Optimization instability and positive bias (`+0.11139`):** Constant `lr=1e-3` Adam for 5 epochs without cosine decay, gradient clipping, or validation checkpointing ended `EXP-012`'s 64–32 network on a noisy `+0.11139` bias iterate (`1.38104` MAE, even though its RMSE `2.60991` already beat `EXP-016` SAE-NN's `2.61565`).
2. **Broken missing-value handling:** Replacing `NaN` with `0.0` after `StandardScaler` (= dataset mean `2.40`) without missingness flags caused `2.19864` departures MAE on `history_nan` rows (`0.70%` of validation, true mean `1.185`) vs XGBoost's `1.60252`, and `1.66908` on `var_nan` vs XGBoost's `1.35356`.
3. **Heavy feature skew and raw discrete calendar inputs:** Variance features reach `10,428` (`departures_variance_4w`) and `12,002` (`arrivals_variance_4w`), while `58%` of `mean_4w` rows are `<= 1.0`. Feeding raw `target_hour_ny`, `day_of_week`, `month`, and `days_*` obscured cyclic and exact `== 0` boundary signals.
4. **Weak architecture without residual anchor:** Plain 3,298-param ReLU + `Softplus` MLPs had to reconstruct `y ~ mean_4w` across three orders of magnitude without normalization or a residual anchor.
5. **Loss–metric mismatch (`47.7%` zeros and `~10x` overdispersion):** Poisson NLL targets conditional means `E[Y|X]`, whereas MAE is minimized by conditional medians. On `history_zero` (`24.45%` of rows, `86%` true zeros, true mean `0.194`), predicting `~0.21` instead of `0` adds MAE across millions of quiet station-hours.
6. **956-date calendar memorization across whole-date splits:** `v005` contains only **956 unique calendar-date vectors** across 44.6M training rows and **204** in validation. Unregularized wide networks (`EXP-020`, `256-128-64`) or nonlinear multi-distance `CalendarTower` heads (`EXP-021`–`EXP-023`) rapidly memorize those 956 daily demand shocks, degrading validation loss after step `0.5–1.0`.

## Results Against Objectives

All metrics below are computed from reloaded best-validation checkpoints (`torch.load(..., weights_only=True)`) on all **9,494,606 `v005` validation rows**. Primary metric: `mean_mae` across departures and arrivals (`mae_delta_vs_four_week` in parentheses vs the `1.35886` four-week baseline).

### Track A — Mean-Calibrated Count Models (17 features)

| Experiment ID | Branch | Candidate | Mean MAE (Delta vs 4w) | Mean RMSE | Empty MAE | Full MAE | Mean Bias | Verdict |
|---|---|---|---:|---:|---:|---:|---:|---|
| Baseline | `main` | Four-week historical average (`EXP-012`) | `1.35886` (—) | `2.67865` | `1.56778` | `1.68789` | `-0.03065` | Baseline |
| `EXP-012` | `main` | XGBoost Poisson, 100 rounds | `1.35515` (`-0.00372`) | `2.59223` | `1.55794` | `1.67396` | `+0.01268` | Prior best |
| `EXP-012` | `main` | Prior MLP 64–32 (`Softplus`, constant LR) | `1.38104` (`+0.02218`) | `2.60991` | `1.62214` | `1.72264` | `+0.11139` | Below baseline |
| `EXP-013` | `main` | Prior MLP 64–64–64 (`Softplus`) | `1.38728` (`+0.02841`) | `2.64371` | `1.63068` | `1.72964` | `+0.06687` | Below baseline |
| `EXP-016` | `main` | Prior SAE + MLP 64–32 (`8` latent) | `1.36025` (`+0.00138`) | `2.61565` | `1.58413` | `1.69649` | `-0.04793` | Near baseline |
| `EXP-018` | `exp/nn-training-and-features` | Log-link MLP 64–32 + cosine LR + grad clip + best-val ckpt | `1.36001` (`+0.00114`) | `2.59939` | `1.59835` | `1.69400` | `+0.02985` | Closed gap via hygiene |
| `EXP-019` | `exp/nn-training-and-features` | `NormalizedMLP` 64–32 + `RichFeatureFrontend` (epoch 1) | `1.35149` (`-0.00737`) | `2.59502` | `1.56492` | `1.67190` | `+0.00582` | Beat baseline & XGBoost |
| `EXP-020` | `exp/nn-training-and-features` | Wider `NormalizedMLP` 256–128–64 (unregularized calendar) | `1.36966` (`+0.01080`) | `2.62608` | `1.59069` | `1.69715` | `+0.03702` | Memorized 956 train dates |
| `EXP-021` | `exp/nn-residual-tabular-arch` | Date-safe two-tower `ResNet` (`CalendarTower`) | `1.35679` (`-0.00208`) | `2.60898` | `1.57483` | `1.68136` | `+0.04826` | Beat baseline; tower overfit |
| `EXP-022` | `exp/nn-residual-tabular-arch` | Date-safe two-tower `PLR + ResNet` (`CalendarTower`) | `1.35802` (`-0.00084`) | `2.60607` | `1.57326` | `1.68227` | `+0.04300` | Beat baseline; tower overfit |
| `EXP-023` | `exp/nn-residual-tabular-arch` | Date-safe two-tower `DCN-v2 + ResNet` (`CalendarTower`) | `1.35576` (`-0.00310`) | `2.60346` | `1.57253` | `1.68055` | `+0.04668` | Best Branch 2 backbone |
| `EXP-024` | `exp/nn-loss-and-distribution` | Cleaned 5-flag linear calendar `DCN-ResNet` Poisson | `1.35109` (`-0.00777`) | `2.58989` | `1.55630` | `1.66872` | `+0.01288` | Beat XGBoost on MAE & RMSE |
| `EXP-025` | `exp/nn-loss-and-distribution` | Cleaned `DCN-ResNet` Negative Binomial (`mu`) | `1.35230` (`-0.00656`) | `2.58790` | `1.55752` | `1.66655` | `+0.02811` | Best single-model RMSE |
| `EXP-026` | `exp/nn-loss-and-distribution` | Cleaned `DCN-ResNet` ZINB (`(1 - pi) * mu`) | `1.35345` (`-0.00541`) | `2.59179` | `1.55718` | `1.66752` | `+0.02739` | Best NLL (`1.42747`) |
| `EXP-029` | `exp/nn-hybrid-sae-and-ensemble` | Joint 8-dim SAE bottleneck + residual anchor Poisson | `1.34812` (`-0.01075`) | `2.58647` | `1.54632` | `1.66057` | `-0.01982` | Best single-seed Track A |
| `EXP-031` | `exp/nn-hybrid-sae-and-ensemble` | **3-seed `DCN-ResNet` Poisson ensemble** (`1.34915 ± 0.00171` per seed) | **`1.34738`** (**`-0.01149`**) | **`2.58295`** | **`1.54764`** | **`1.66026`** | **`+0.00006`** | **Best Track A overall** |

### Track B — MAE / Median-Optimized & Exact Distributional Median Models (17 features)

These predictions estimate conditional medians (reducing MAE substantially on right-skewed zero-heavy counts) at the cost of negative mean bias relative to unbiased `E[Y|X]` estimators:

| Experiment ID | Branch | Candidate | Mean MAE (Delta vs 4w) | Mean RMSE | Empty MAE | Full MAE | Mean Bias | Notes |
|---|---|---|---:|---:|---:|---:|---:|---|
| Sanity ref | — | Four-week baseline exact Poisson median | `1.31879` (`-0.04007`) | — | — | — | — | Post-hoc median check |
| Sanity ref | — | `EXP-012` XGBoost exact Poisson median | `1.27512` (`-0.08374`) | — | — | — | — | Post-hoc median check |
| `EXP-021` | `exp/nn-residual-tabular-arch` | `ResNet` exact Poisson median | `1.28466` (`-0.07421`) | `2.62662` | `1.48406` | `1.59238` | `-0.15296` | — |
| `EXP-022` | `exp/nn-residual-tabular-arch` | `PLR + ResNet` exact Poisson median | `1.28490` (`-0.07396`) | `2.62401` | `1.48173` | `1.59209` | `-0.15981` | — |
| `EXP-023` | `exp/nn-residual-tabular-arch` | `DCN-ResNet` exact Poisson median | `1.28185` (`-0.07702`) | `2.62108` | `1.48090` | `1.58983` | `-0.15665` | — |
| `EXP-024` | `exp/nn-loss-and-distribution` | Cleaned `DCN-ResNet` exact Poisson median | `1.27769` (`-0.08117`) | `2.60980` | `1.46526` | `1.57895` | `-0.18970` | — |
| **`EXP-025`** | `exp/nn-loss-and-distribution` | **Cleaned `DCN-ResNet` `nb_exact_median`** | **`1.26938`** (**`-0.08948`**) | `2.64465` | **`1.39972`** | **`1.53107`** | `-0.39040` | **Lowest MAE overall** |
| `EXP-026` | `exp/nn-loss-and-distribution` | Cleaned `DCN-ResNet` `zinb_exact_median` | `1.26953` (`-0.08934`) | `2.63851` | `1.41429` | `1.54045` | `-0.35443` | Best likelihood (`1.42747`) |
| `EXP-027` | `exp/nn-loss-and-distribution` | Cleaned `DCN-ResNet` direct L1 loss | `1.27896` (`-0.07990`) | `2.62777` | `1.42938` | `1.55591` | `-0.31308` | Single-seed direct L1 |
| `EXP-028` | `exp/nn-loss-and-distribution` | SmoothL1 ablation (`beta = 0.5`) | `1.30557` (`-0.05330`) | `2.60993` | `1.46219` | `1.58836` | `-0.24206` | MAE–RMSE Pareto |
| `EXP-028` | `exp/nn-loss-and-distribution` | SmoothL1 ablation (`beta = 2.0`) | `1.33280` (`-0.02607`) | `2.59810` | `1.50165` | `1.62569` | `-0.12217` | MAE–RMSE Pareto |
| `EXP-029` | `exp/nn-hybrid-sae-and-ensemble` | Joint 8-dim SAE exact Poisson median | `1.27451` (`-0.08436`) | `2.60886` | `1.45592` | `1.57100` | `-0.22494` | — |
| `EXP-031` | `exp/nn-hybrid-sae-and-ensemble` | 3-seed Poisson ensemble exact Poisson median | `1.27449` (`-0.08437`) | `2.60388` | `1.45741` | `1.57126` | `-0.20280` | Beats XGBoost Poisson median |
| `EXP-031` | `exp/nn-hybrid-sae-and-ensemble` | 3-seed direct L1 mean ensemble (`1.28005 ± 0.00163` per seed) | `1.27693` (`-0.08194`) | `2.61529` | `1.42606` | `1.55124` | `-0.31783` | `1.27716` under med-of-3 |

### Separate 19-Feature Ablation (`EXP-030`, adding `departure_weeks_observed` and `arrival_weeks_observed`)

| Experiment ID | Track | Mean MAE (Delta vs 4w) | Diff vs 17-feat Equivalent | Mean RMSE | Empty MAE | Full MAE | Mean Bias |
|---|---|---:|---:|---:|---:|---:|---:|
| `EXP-030-trackA` | Track A Poisson (`19` feats) | `1.35124` (`-0.00763`) | `+0.00015` vs `EXP-024` | `2.59236` | `1.55578` | `1.66921` | `+0.01130` |
| `EXP-030-l1` | Track B direct L1 (`19` feats) | `1.27803` (`-0.08083`) | `-0.00093` vs `EXP-027` | `2.62836` | `1.42559` | `1.55292` | `-0.32415` |

## Business Evaluation

- Result against the business success threshold: Formal business thresholds remain open (`CHK-001` pending in `work/checks.md`), so no threshold pass/fail is claimed.
- Expected value and error costs: Downstream station-rebalancing decisions depend on whether operators act on expected demand (`E[Y|X]`, where underpredicting busy hours is costly; served by Track A unbiased Poisson/NB models) or point-count accuracy under L1 (`EXP-025` `nb_exact_median` / `EXP-027` L1). Notably, a single probabilistic NB (`EXP-025`) or Poisson ensemble (`EXP-031-trackA`) supplies **both** an unbiased conditional mean (`1.34738` / `1.35230` MAE, `~0` bias) and an exact discrete median (`1.26938` / `1.27449` MAE) from one fitted distribution.
- Fitness for intended use: Coursework retrospective evaluation only (`v005` mixed-date split); not yet cleared for operational midnight-cutoff deployment (`CHK-003` pending).
- Stakeholder interpretation: With proper feature scaling, missingness indicators, residual anchoring, and date-safe regularization, neural networks are no longer behind the four-week average or XGBoost — they outperform both on MAE, RMSE, empty hours, and full hours using the same 17 inputs.

## Analytic Evaluation

- Final-partition result: **The 9,674,736-row `test` split remained strictly sealed and was never read or scored.** Validation checkpoint selection occurred on `split=validation`.
- Robustness across repetitions, time, or samples: In `EXP-031` across seeds `(42, 123, 777)`, Track A Poisson `dcn_resnet` achieved `1.34915 ± 0.00171` MAE (`1.35109`, `1.34847`, `1.34789`), `2.58818 ± 0.00221` RMSE, and `+0.00006 ± 0.01482` bias — every individual seed outperformed both the four-week average (`1.35886`) and XGBoost (`1.35515`). Direct L1 (`EXP-031-l1`) achieved `1.28005 ± 0.00163` MAE and `2.62439 ± 0.00838` RMSE across the same three seeds. Date-level cluster uncertainty across the 204 validation dates has not been bootstrapped (`CHK-005` remains `Pending`).
- Subgroup and fairness findings: On observed shortage (`was_empty`) and overflow (`was_full`) station-hours, `EXP-031-trackA` cut MAE to `1.54764` (`-0.02014` vs baseline `1.56778` and below XGBoost `1.55794`) and `1.66026` (`-0.02763` vs baseline `1.68789` and below XGBoost `1.67396`); `EXP-025` `nb_exact_median` reached `1.39972` empty MAE and `1.53107` full MAE.
- Error analysis (departures MAE across diagnostic slices):
  - `history_nan` (`0.70%` of rows): baseline `2.46412` -> prior NN `2.19864` -> XGBoost `1.60252` -> `EXP-024` `1.43369` -> `EXP-025` mean `1.40829` -> `EXP-027` L1 `1.18497`.
  - `var_nan` (`1.78%` of rows): baseline `1.65184` -> prior NN `1.66908` -> XGBoost `1.35356` -> `EXP-024` `1.30495` -> `EXP-027` L1 `1.12024`.
  - `holiday` (`1.56%` of rows): baseline `1.81164` -> prior NN `1.56758` -> XGBoost `1.54731` -> `EXP-023` `1.40255` -> `EXP-024` `1.43656` -> `EXP-027` L1 `1.39695`.
  - `history_zero` (`24.45%` of rows): baseline `0.19387` -> `EXP-024` mean `0.30320` -> `EXP-027` L1 `0.19610`.
- Calibration, sensitivity, or sanity checks: All reported metrics come strictly from reloaded `weights_only=True` checkpoints verified with SHA-256 digests (`reports/modeling/nn_investigation/branch{1..4}_*.json`, registered as `ART-054`–`ART-057`). All 25 unit tests (`14` Spark + `11` NN investigation guardrails, frontend shapes, NB/ZINB finite gradients, exact discrete medians, and checkpoint round-trips) and Ruff lint/format checks pass on `main`.

## Limitations and Risks

- Data limitations: `v005` uses randomly split whole dates (`v002` lineage, 956 train / 204 validation calendar signatures) and retrospective four-week trip history; public trip publication timing does not verify midnight-as-of availability (`CHK-003` pending).
- Method limitations: Because `split=validation` was used for half-epoch early checkpoint selection across 14 experiments, validation scores carry selection optimism until verified on the sealed `test` split (or on `v001` forward-in-time dates). Track B direct L1 / exact medians minimize MAE via `-0.20` to `-0.39` negative mean bias, so downstream rebalancing simulation should use Track A expected counts or full NB/ZINB predictive distributions rather than point medians alone.
- Generalizability: Tested on `v005` random-date retrospective splits only; forward-in-time drift (`v001`) remains unmeasured for these neural models.
- Privacy, fairness, and safety: Uses aggregate public station-hour counts only; `station_id` and rider data are excluded (`FORBIDDEN_INPUTS` enforced in `nn_eval.py`).
- Exploratory findings not used for success: Post-hoc `zero_cal=True` probe (`task-163`), Poisson-median XGBoost sanity check (`1.27512`), and the `EXP-030` 19-feature ablation (`+0.00015` / `-0.00093`) are clearly separated from primary 17-feature evaluation.

## Evaluation Decision

- Recommendation: Shortlist **`EXP-031-trackA` (3-seed 5-flag `dcn_resnet` Poisson ensemble: `1.34738` MAE, `2.58295` RMSE, `+0.00006` bias)** and **`EXP-029` (single-model Joint 8-dim SAE Poisson: `1.34812` MAE, `2.58647` RMSE)** for mean-calibrated forecasting, alongside **`EXP-025` (`dcn_resnet` Negative Binomial: `1.35230` mean MAE / `2.58790` RMSE / `1.26938` `nb_exact_median` MAE)** when full overdispersed count distributions or minimum-MAE integer medians are needed, and **`EXP-031-l1` (`1.27693` MAE)** for direct L1 regression.
- Evidence strength: Moderate-to-strong retrospective validation evidence across 44.6M train / 9.49M validation rows and 3 independent seeds; awaiting sealed-`test` confirmation and forward-in-time (`v001`) / date-clustered uncertainty checks.
- Conditions or required follow-up: Before opening `split=test`, confirm with the project owner whether final test evaluation should score Track A (unbiased expected counts), Track B (MAE/median), or both (dual output from NB / Poisson ensemble), and whether to resolve open Business Understanding thresholds (`CHK-001`) and forward-in-time checks (`CHK-003`, `CHK-005`).
- Continue to deployment, revisit an earlier stage, or stop: **Hold in Stage 08 — Evaluation** (`split=test` sealed) until the owner authorizes final held-out `test` evaluation or requests forward-in-time validation on `v001`.
