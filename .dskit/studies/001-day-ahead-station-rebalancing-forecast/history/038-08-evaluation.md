<!-- History entry: 038; IBM step: 08; Created: 2026-12-03T11:33:58+00:00; Reason: Compare the completed full-data grid under the fixed validation measure -->

# 08 — Evaluation: Full representation and count-model grid

All models used the same 44,618,527 labeled training rows and the same 9,494,606 validation rows of v005. The full-data grid combines EXP-012 and EXP-013 with EXP-016 and EXP-017. The entries show mean departure and arrival MAE.

| Representation | Poisson | XGBoost | Neural 64–32 | Neural 64–64–64 |
|---|---:|---:|---:|---:|
| All 17 inputs | 2.20834 | 1.35515 | 1.38104 | 1.38728 |
| PCA | 2.22085 | 1.44072 | 1.41111 | 1.41484 |
| AE | 2.47657 | 1.53629 | 1.37246 | 1.36572 |
| VAE | 2.18456 | 1.38727 | 1.36650 | 1.40420 |
| DAE | 2.45837 | 1.53573 | 1.38964 | 1.38269 |
| SAE | 2.52729 | 1.45755 | 1.36025 | 1.36887 |

The history benchmark scored 1.35886. The 64–32 network with eight sparse-autoencoder features was the strongest reduced candidate at 1.36025, 0.00138 higher than history. It improved mean MAE by 0.02079 relative to the 64–32 network with 17 features. Among the deeper networks, AE led at 1.36572. Unreduced XGBoost led the full grid.

The original uncompressed XGBoost used native missing values. The new reduced representations used train-standardized features, with missing standardized inputs filled with zero before reduction. The comparison scores full configurations, including preprocessing. The differences describe one retrospective mixed-date split and one seed, with no uncertainty estimate or business threshold. The test split remained sealed.
