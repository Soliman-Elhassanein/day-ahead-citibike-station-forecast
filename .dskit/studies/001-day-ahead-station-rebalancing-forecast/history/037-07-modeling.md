<!-- History entry: 037; IBM step: 07; Created: 2026-12-03T11:22:27+00:00; Reason: Fill the remaining full-data representation and model combinations -->

# 07 — Modeling: Complete the full-data feature-reduction grid

EXP-016 fills 21 missing combinations: Poisson regression on all 17 inputs, and four predictors on each of five eight-feature representations. The four predictors are Poisson regression, XGBoost, the 64–32 neural network, and the 64–64–64 neural network. Combine with the three frozen configurations from EXP-012 and EXP-013 for the final 24-cell validation table.

Use all 44,618,527 labeled training rows and all 9,494,606 validation rows from v005. Fit input means and scales on training rows and fill missing standardized values with zero. Fit PCA by covariance eigendecomposition and train AE, VAE, DAE, and SAE on training rows for five epochs of 8,192 rows per batch with the pilot loss definitions. Standardize all latent features using training statistics.

Match the existing full-data neural setup and XGBoost settings. Fit Poisson regression with alpha 0.01 and Newton-Cholesky with a 300-iteration cap. Use seed 42 with no search. Compare overall mean MAE with the four-week history benchmark and report departure and arrival MAE and RMSE, with observed empty and full slices. The test split remains sealed. A single retrospective run per configuration gives descriptive scores.
