<!-- History entry: 034; IBM step: 08; Created: 2026-12-03T10:58:24+00:00; Reason: Compare the full-data fits with the history benchmark on all validation rows -->

# 08 — Evaluation: Full training on v005

EXP-012 scored all 9,494,606 validation station-hours after fitting on all 44,618,527 labeled training rows.

| Method | Departure MAE | Arrival MAE | Mean MAE | Empty-hour mean MAE | Full-hour mean MAE |
|---|---:|---:|---:|---:|---:|
| Four-week history | 1.36167 | 1.35606 | 1.35886 | 1.56778 | 1.68789 |
| XGBoost | 1.35734 | 1.35296 | 1.35515 | 1.55794 | 1.67396 |
| Neural network | 1.38076 | 1.38132 | 1.38104 | 1.62214 | 1.72264 |

XGBoost reduced overall MAE by 0.00372 counts, about 0.27%. It also reduced both target RMSE values and both observed status-slice MAEs. The neural network reduced both RMSE values but increased MAE. The small advantage on overall MAE is descriptive. The test split is sealed, and uncertainty across dates, forward-in-time results, and business acceptance are open. Keep XGBoost and the four-week benchmark for a later, predeclared test.
