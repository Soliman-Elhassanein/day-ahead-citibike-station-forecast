# Feature importance reports (EXP-037 to EXP-042)

These reports show which of the 17 inputs the Spark-trained models use, and how much each input is worth. All of them use the v006 validation split. None reads the test split. The combined findings are in [evaluation entry 043](../../../.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/043-08-evaluation.md). How to rerun them is in the main [README](../../../README.md#6-feature-importance).

Importance is measured in mean absolute error (MAE), in trips per station-hour, averaged over departures and arrivals. A positive number means the forecast gets worse without the input. Unless noted otherwise, intervals are 95% ranges from 2,000 resamples of whole validation dates.

## Files by experiment

| Experiment | Method | Results | Run log |
|---|---|---|---|
| [EXP-037](../../../.dskit/studies/001-day-ahead-station-rebalancing-forecast/experiments/EXP-037.md) | Marginal permutation; XGBoost gain and TreeSHAP | `exp037_permutation_importance.json`, `exp037_xgboost_importance.json` | `exp037_permutation.log` |
| [EXP-038](../../../.dskit/studies/001-day-ahead-station-rebalancing-forecast/experiments/EXP-038.md) | Conditional permutation | `exp038_conditional_importance.json` | `exp038_conditional.log` |
| [EXP-039](../../../.dskit/studies/001-day-ahead-station-rebalancing-forecast/experiments/EXP-039.md) | Drop-group retraining (LOCO) | `exp039_loco_importance.json`, `exp039_loco_nn_training.json`, `exp039_loco_xgboost_training.json` | `exp039_train_nn.log`, `exp039_train_xgb.log`, `exp039_score.log` |
| [EXP-040](../../../.dskit/studies/001-day-ahead-station-rebalancing-forecast/experiments/EXP-040.md) | Accumulated local effects; XGBoost SHAP interactions | `exp040_ale.json`, `exp040_xgboost_interactions.json` | `exp040_ale.log`, `exp040_interactions.log` |
| [EXP-041](../../../.dskit/studies/001-day-ahead-station-rebalancing-forecast/experiments/EXP-041.md) | SAGE | `exp041_sage.json` | `exp041_sage.log` |
| [EXP-042](../../../.dskit/studies/001-day-ahead-station-rebalancing-forecast/experiments/EXP-042.md) | Permutation by regime; ranking agreement across models | `exp042_regime_stability.json` | `exp042_regimes.log` |

## Other files

- `figures/`: five figures made by `citibike_spark.importance_figures` from the JSON reports.
  - `permutation_vs_conditional.png`: EXP-037 vs EXP-038.
  - `loco_retraining.png`: EXP-039, with the seed-to-seed gap shaded.
  - `ale_curves.png`: EXP-040.
  - `sage_values.png`: EXP-041.
  - `regime_heatmap.png`: EXP-042, Track B.
- `methods_survey.md`: the literature survey that chose the methods, with references. The references were not checked one by one.
- `queue_status.log`: start, finish, wait and failure times for the EXP-038 to EXP-042 runs. It includes the failed attempts described in EXP-042 and EXP-039.

## Reading the logs

The logs are full stdout and stderr captures. Some hold Java stack traces from the failed attempts (a hung UDF task, a GPU memory clash and two hour-key bugs). Each experiment record explains these failures. Each JSON report is written by the final, successful run of its stage. That run reused passes cached by earlier attempts where a bug could not have affected them; the affected passes were deleted and recomputed (EXP-042 and EXP-039, Failures sections). The XGBoost-stage log of EXP-037 was empty and was removed.
