<!-- History entry: 030; IBM step: 07; Created: 2026-12-03T09:44:14+00:00; Reason: Plan the six representations and three predictors for hourly trip counts -->

# 07 — Modeling: Screen representations and hourly count predictors

## Modeling plan

- Predict matched departures and arrivals for each station-hour in training export v004. Use the four-week same-hour means as the comparison, with the training target mean as a fallback when history is missing.
- Compare six representations (none, PCA, standard autoencoder, variational autoencoder, denoising autoencoder, sparse autoencoder) crossed with three predictors (regularized Poisson regression, XGBoost with a Poisson objective, and a feed-forward neural network with Poisson loss).
- Use mean validation MAE across the two targets as the primary screening measure. Record MAE and RMSE by target for all rows and separately for observed empty and full hours. Score unrounded, nonnegative count predictions. Compare each candidate's primary score with the history baseline. Use this comparison to shortlist candidates. Business success thresholds remain open.
- Use one fixed configuration for each combination with eight latent features, 15 epochs for neural fits, and 100 boosting rounds. Use seed 42 and the same uniform reservoir samples of 100,000 eligible train rows and 30,000 eligible validation rows. Rows need both trip-count labels. Spend no budget on hyperparameter searches or test scoring in this screen.
- Fit median imputation, scaling, and representation learning on train only. Model inputs are local hour, weekday, weekend, month, holiday and break distances, and four-week trip means and variances. Use the empty and full flags only for validation breakdowns.
- This is a retrospective mixed-date comparison. Archive publication delays and cross-split history are inherited. A single sampled run supplies descriptive screening scores. Uncertainty across dates and forward-in-time performance remain unmeasured.

## Reproducibility

Run `citibike_spark.model_grid` using the command in README.md. The output records the seed, data fingerprint, sample hashes, versions, device, feature list, and per-combination scores and runtimes. EXP-010 covers the entire fixed grid.
