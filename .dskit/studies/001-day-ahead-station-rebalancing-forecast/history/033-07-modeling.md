<!-- History entry: 033; IBM step: 07; Created: 2026-12-03T10:55:38+00:00; Reason: Train the two shortlisted models on the complete eligible v005 training split -->

# 07 — Modeling: Full training of the shortlisted count forecasts

Fit the two leading configurations from EXP-010, XGBoost and the feed-forward count network, using all 17 inputs and all 44,618,527 labeled v005 training rows. Score every one of the 9,494,606 validation rows, compare against the four-week historical mean with the training target mean as the missing-history fallback, and leave test sealed.

Use the pilot's primary measure, mean MAE across both counts. Report departure and arrival MAE and RMSE, plus the observed empty and full subsets. Treat improvement on overall MAE as the screening criterion. Business and deployment acceptance remain open.

Use seed 42 and no hyperparameter sweep. XGBoost fits 100 rounds per target at depth 6 and learning rate 0.1, with native missing handling and a 256-bin quantile matrix. The same two-hidden-layer network from the pilot trains for five full epochs, in batches of 8,192, with Adam and Poisson loss. Fit input means and scales on train and fill missing standardized inputs with zero. This full-data run uses CUDA and saves reloadable model weights.

EXP-012 controls the run. Reproduce it with the full training command in README.md. Validation remains retrospective and mixed-date. The run does not establish forward-in-time or midnight-as-of performance.
