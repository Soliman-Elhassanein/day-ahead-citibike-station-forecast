<!-- History entry: 042; IBM step: 08; Created: 2026-12-05T09:44:21+00:00; Reason: Evaluate the Spark pipeline with GPU training (EXP-032..036), date-clustered uncertainty, and the test-unseal decision -->

# 08 — Evaluation: Day-ahead station rebalancing forecast

Status: Completed

The owner delegated the open decisions on 2026-12-05 and set one priority: training must run on the GPU. This iteration moves full-scale modeling and evaluation onto Apache Spark with GPU training (`W-025`), measures date-level uncertainty (`CHK-005`), and applies a pre-registered rule for the test split (`EXP-036`). All results use `data/processed/training_data/v006` (EXP-032): the same 44,618,527 train and 9,494,606 validation rows as v005. The 9,674,736-row test split was not read.

## Pipeline decisions

- **Neural networks:** PySpark `TorchDistributor(local_mode=True, use_gpu=True)` trains on the RTX 5070 Ti (EXP-034).
- **Boosted trees:** `xgboost.spark` with `device="cuda"` (EXP-035).
- **Spark MLlib:** rejected because it trains only on the CPU.
- **Feature prep and statistics:** Spark computes them. They match the NumPy path to `2.7e-14` (EXP-032).
- **Scoring:** Spark `predict_batch_udf` runs the models on the GPU and Spark aggregates the metrics. It reproduces the earlier checkpoints exactly (EXP-033).
- **Feature reductions:** PCA, SVD, ICA and the autoencoders were not migrated. EXP-010, EXP-016 and EXP-017 showed no gain from them, and none is shortlisted.

## Results Against Objectives

Validation, 9,494,606 rows. Uncertainty comes from 2,000 bootstrap resamples of the 204 validation dates (seed 42).

| Experiment ID | Candidate | Mean MAE | MAE 95% CI | Δ vs four-week [95% CI] | Guardrails | Verdict |
|---|---|---:|---|---|---|---|
| EXP-033 | `four_week` | `1.35886` | [1.3146, 1.4035] | — | bias `-0.0307`, RMSE `2.6787`, empty `1.5678`, full `1.6879` | Baseline |
| EXP-035 | `xgboost_spark_gpu` | `1.35417` | [1.3117, 1.3982] | `-0.00469` [-0.0232, +0.0112] | bias `+0.0135`, RMSE `2.5835`, empty `1.5573`, full `1.6718` | Comparator; gain not established |
| EXP-034 | `spark_trackA_ensemble` | `1.35217` | [1.3095, 1.3980] | `-0.00670` [-0.0252, +0.0093] | bias `+0.0303`, RMSE `2.5867`, empty `1.5545`, full `1.6671` | Track A; gain not established, bias above 0.02 |
| EXP-034 | `spark_trackB_nb_median` | `1.26967` | [1.2258, 1.3135] | `-0.08919` [-0.1090, -0.0714] | bias `-0.3860`, RMSE `2.6473`, empty `1.4010`, full `1.5344` | **Track B; clearly beats baseline** |
| EXP-034 | `spark_trackA_ensemble_poisson_median` | `1.27717` | [1.2343, 1.3236] | `-0.08169` [-0.0997, -0.0661] | bias `-0.1731`, RMSE `2.6056`, empty `1.4618`, full `1.5759` | Clearly beats baseline (median decode) |
| EXP-033 | `prior_EXP031_trackA_ensemble` | `1.34738` | [1.3047, 1.3936] | `-0.01149` [-0.0292, +0.0044] | bias `+0.0001`, RMSE `2.5829`, empty `1.5476`, full `1.6603` | Prior Track A; gain not established |
| EXP-033 | `prior_EXP025_nb_median` | `1.26938` | [1.2252, 1.3135] | `-0.08948` [-0.1093, -0.0720] | bias `-0.3904`, RMSE `2.6447`, empty `1.3997`, full `1.5311` | Prior Track B; parity reference |

## Business Evaluation

- Result against the business success threshold: No business threshold is set (`CHK-001` still pending). The statistical rule was pre-registered in `reports/modeling/spark_gpu/test_preregistration.json`.
- Expected value and error costs: Not quantified; operator costs are unknown.
- Fitness for intended use: Track B gives integer forecasts that clearly beat the four-week average, by 0.07–0.11 MAE per station-hour across dates. Track A (expected counts) is not clearly better than the baseline.
- Stakeholder interpretation: For "how many bikes leave or arrive" at a station-hour, use the NB median. Mean-calibrated models are fine for totals, but they don't beat the simple average with any confidence.

## Analytic Evaluation

- Final-partition result: Not run. The test split stays sealed because the Track A unseal condition failed (`1.35217` > `1.34938`). See `EXP-036`.
- Robustness across repetitions, time, or samples: Track B reproduced across pipelines (1.26938 → 1.26967). Track A did not (1.34738 → 1.35217). Its seeds spread 1.3496–1.3564, more than the earlier ±0.0017 suggested.
- Subgroup and fairness findings: The empty-hour and full-hour slices follow the overall ranking (table above).
- Error analysis: Track A runs pick checkpoints at step 0.5–1.0 of 5, so early noise drives which checkpoint wins. Seed 42 ended with +0.061 bias.
- Calibration, sensitivity, or sanity checks: No NaN or negative predictions. Row counts match.

## Limitations and Risks

- Date-level intervals cover day-to-day variation within the 2023–2026 window. They don't cover forward-in-time drift (`CHK-003` is still open).
- The GPU training process holds the full training split in GPU memory (about 3.5 GB). That fits one 16 GB card, but a much larger dataset would need per-epoch streaming.

## Evaluation Decision

- Keep the test split sealed.
- Shortlist Track B (`spark_trackB_nb_median`, EXP-034).
- Open `W-026` to stabilize Track A training before writing a new pre-registration.
- `CHK-005` passes.
