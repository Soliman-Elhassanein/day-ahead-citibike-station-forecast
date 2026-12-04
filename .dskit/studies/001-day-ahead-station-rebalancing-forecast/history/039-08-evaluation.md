<!-- History entry: 039; IBM step: 08; Created: 2026-12-04T09:02:00+00:00; Reason: Retire standalone Poisson regression and use the four-week history reference -->

# 08 — Evaluation: Four-week baseline comparison for active models

The four-week historical average is the baseline for future comparisons. The standalone Poisson regression is retired. XGBoost and both neural architectures remain active. The fitted algorithms keep their count objectives. Existing experiment records preserve the original reported results.

The baseline MAE was 1.3589 on all 9,494,606 v005 validation rows. The table gives overall MAE and the change from that baseline in parentheses. Negative values mean lower error. Scores come from the completed full-data experiments.

| Feature setup | XGBoost | Neural 64–32 | Neural 64–64–64 |
|---|---:|---:|---:|
| All 17 inputs | 1.3551 (-0.0037) | 1.3810 (+0.0222) | 1.3873 (+0.0284) |
| PCA | 1.4407 (+0.0819) | 1.4111 (+0.0522) | 1.4148 (+0.0560) |
| AE | 1.5363 (+0.1774) | 1.3725 (+0.0136) | 1.3657 (+0.0069) |
| VAE | 1.3873 (+0.0284) | 1.3665 (+0.0076) | 1.4042 (+0.0453) |
| DAE | 1.5357 (+0.1769) | 1.3896 (+0.0308) | 1.3827 (+0.0238) |
| SAE | 1.4575 (+0.0987) | 1.3602 (+0.0014) | 1.3689 (+0.0100) |

The active training entry points now report this difference for all hours and for the observed empty and full subsets. The test split remains sealed.
