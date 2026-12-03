<!-- History entry: 031; IBM step: 08; Created: 2026-12-03T10:01:23+00:00; Reason: Record the completed validation grid and compare it with the history benchmark -->

# 08 — Evaluation: Retrospective count-model screening grid

EXP-010 compared 18 combinations on the same 30,000 eligible validation rows. The four-week history benchmark averaged 1.3492 MAE across departures and arrivals. XGBoost using all 17 inputs led the fitted models at 1.3596 MAE, followed by the neural network with all inputs at 1.3642. PCA with the neural network led the eight-feature representations at 1.4022.

All fitted models scored above the history benchmark on overall MAE. Compared with the benchmark, the uncompressed neural network had lower RMSE in both targets and lower mean MAE during observed full hours (1.7043 versus 1.7275). Its MAE during observed empty hours was 1.5976 versus 1.5947. The empty and full slices have 2,545 and 3,341 rows respectively and may overlap. See the report for both targets and every combination.

This comparison uses one sample and seed with fixed model settings. The test split stayed sealed. Error-rate uncertainty by forecast date, forward-in-time performance, midnight-as-of availability, and business acceptance are open. The history benchmark stays the reference for further evaluation. The first validation scores support carrying forward the uncompressed XGBoost and neural network if the study proceeds to a larger comparison.
