# The Machine-Learning Side — Discussion Guide

What the ML problem is, what was tried, where the code and reports live, which numbers and figures to show, and the questions you should expect.

---

## 1. One-paragraph framing

The task: **forecast hourly departures and arrivals at New York Citi Bike stations, one day ahead.** Every forecast is made at New York midnight for the next 24 hours, for every station. The purpose is operational — the counts tell rebalancing teams which stations will run empty or full. It is a **count-regression / forecasting** problem (not classification), evaluated as **MAE in trips per station-hour** against a strong four-week seasonal baseline, with a sealed test set that has never been read.

## 2. The setup

- **Targets**: the hour's `departures` and `arrivals` (two counts per station-hour row).
- **Inputs (17)**: target hour, day of week, weekend flag, month, distances to the next federal holiday and to small/medium/large/summer school breaks, plus the same station's **mean and variance of departures and arrivals at the same weekday and hour over the previous four weeks**. Station ID is a join key only — never an input.
- **Empty/full flags** (`was_empty`, `was_full`) are evaluation slices only, never inputs.
- **Split**: whole forecast dates assigned at random (seed 42, 70/15/15) — 44.6M train rows, 204 validation dates (9.49M rows), 206 test dates (9.67M rows). A time-ordered split variant (v001) exists for forward-in-time questions.
- **The test split is sealed**: `spark_gpu score --split test` refuses unless a pre-registered condition file matches and `--unseal-test` is passed. A Track A pre-registration condition **failed**, so nothing has ever been scored on test (EXP-036) — say this out loud; it is a strength.

## 3. What was tried (the model journey)

| Step | Evidence |
|---|---|
| Grid of 6 input representations × 3 count predictors on a sample | EXP-010 (`reports/modeling/retrospective_grid.json`) |
| Shortlisted models on all v005 rows (63.8M) | EXP-012, EXP-013 |
| Missing grid combinations at full scale | EXP-016/017 |
| Deep NN investigation (architectures, losses, features, ensembles) | EXP-018..031 (branches 1–4, `nn_train.py`) |
| Migration to the Spark GPU path (v006) | EXP-032..035 (`spark_gpu.py`) |
| Track A stabilization attempt | EXP-034/036 — pre-registration failed, test kept sealed |
| Feature-importance study, six literature methods | EXP-037..042 |

Model families on the Spark path:

- **Track A**: Poisson ensemble of 3 seeds (DCN-ResNet networks).
- **Track B** (the champion): **negative-binomial DCN-ResNet** whose forecast is the **exact median count**.
- **XGBoost** (Poisson objective) and a **four-week same-slot average** baseline.
- A standalone Poisson GLM was tried and **retired** (2026-12-04) — recorded, not erased.

## 4. The results to cite (validation, never test)

| Candidate | MAE (trips/station-hour) |
|---|---:|
| **Track B — NB median (shortlisted)** | **1.2697** |
| Track A — Poisson ensemble | 1.3522 |
| XGBoost | 1.3542 |
| Four-week same-slot average (baseline) | 1.3589 |

- Track B beats the baseline by ~0.09 MAE; the **95% interval of the paired gap is −0.109 to −0.071** (2,000 whole-date bootstrap resamples, seed 42) — the interval excludes zero. Report the interval, not just the point estimate.
- Track A and XGBoost are **not clearly better than the baseline** — and Track A is run-to-run unstable (W-026, open).
- Retraining seed noise is 0.006 MAE (EXP-039) — smaller effects are within noise.

## 5. Feature importance (EXP-037..042) — the story of *why*

Six methods, run on all 9.49M validation rows: marginal and conditional permutation, drop-group retraining (LOCO), ALE curves, TreeSHAP interactions, SAGE, and regime/stability analysis. All six agree:

1. **The four-week history is the model.** Permuting it costs +1.93 MAE; retraining without it costs +0.92; SAGE gives it ~95% of the attainable loss reduction.
2. **Hour of day is the only calendar input with clear standalone value** (+0.03 conditional permutation).
3. **Other calendar inputs are largely redundant on average** — all 13 together are worth only 0.017–0.025 MAE after retraining.
4. **But they matter where they apply**: on the 3 validation holiday dates, holiday/weekday inputs are worth **+0.32 to +0.35 MAE each** (~26% of holiday error). Averages hide regime effects — a good discussion point.
5. Removable inputs identified: `is_weekend`, the four `days_since_previous_*`, and (for Track B) the history variances — dropping them costs nothing.

## 6. Where to show things from

```text
src/citibike_spark/spark_gpu.py          # train-nn / train-xgb / score + bootstrap evaluation
src/citibike_spark/model_grid.py         # the 17 feature definitions (FEATURES)
src/citibike_spark/nn_models.py          # network architectures (DCN-ResNet, Track A/B heads)
src/citibike_spark/feature_importance.py # + feature_loco.py, feature_effects.py, feature_sage.py
reports/modeling/spark_gpu/score_validation.json   # champion numbers + 95% intervals
reports/modeling/feature_importance/figures/
├── permutation_vs_conditional.png      # history dominates; hour is the only calendar standout
├── ale_curves.png                      # near-linear history effect (+1 trip per +1 history trip)
├── loco_retraining.png                 # what retraining without each group costs
├── regime_heatmap.png                  # holiday/weekend/rush-hour regime effects
└── sage_values.png                     # fair credit sharing across inputs
reports/modeling/nn_investigation/       # the EXP-018..031 branch evidence
.dskit/.../experiments/                  # one record per experiment, EXP-001..EXP-044
```

### Suggested show order

1. The problem + the 17 inputs (one slide: calendar + four-week history).
2. The results table with the **confidence interval** — median NB beats a strong baseline; the others do not.
3. **`permutation_vs_conditional.png`** — the model is basically "recent history, adjusted by hour".
4. **`regime_heatmap.png`** — the same inputs matter 30× more on holidays; why overall averages mislead.
5. The sealed-test discipline: pre-registered condition, condition failed, test untouched. Explain *why* (prevent metric shopping / overfitting to the final partition).
6. Honest limitations (below) — discuss them before being asked.

## 7. Limitations to present honestly

- **Retrospective data**: the four-week history uses trips as published in monthly archives; publication delay means counts may not have been knowable at midnight. The leakage audit gate (CHK-003) is open for this reason.
- **Random date split** measures performance within 2023–2026, not strictly forward in time (v001 keeps the time-ordered split).
- **Track A run-to-run instability** is unresolved (W-026 — the current modeling next action).
- Business success thresholds are not yet set by the owner (CHK-001); no deployment plan yet (CHK-007/008).
- Weather forecasts are a proposed extra input, parked until the owner approves (thought backlog).

## 8. Questions to expect (with answers)

- **Why MAE and not RMSE?** Operational use: operators act on typical station-hour errors; MAE keeps the metric in interpretable "trips per station-hour" units and is robust to the heavy tail of very busy stations. RMSE and bias are also reported (`score_validation.json`).
- **Why the median, not the mean?** Track B models counts with a negative-binomial head and outputs the exact median — for skewed count distributions the median is the better central forecast under MAE, and it stays a valid integer count.
- **Why not an LSTM/Transformer for time series?** The informative signal is the same-slot history (4 weeks back), which is a precomputed window feature; a sequence model would add cost without new information, and the big-data standard requires Spark-integrated training. The NN investigation (EXP-018..031) tested architectures, losses and ensembles systematically; ensembling three seeds (Track A) is *unstable* — that is why Track B is the shortlist.
- **How do you prevent leakage?** One midnight cutoff shared by each forecast day; features use only same-slot history; empty/full flags are evaluation-only; test split sealed behind a pre-registration gate; split isolation verified in EXP-005. The known open gap: archive publication delay (CHK-003).
- **Is 0.09 MAE actually useful?** It is measured with date-clustered uncertainty (95% interval −0.109..−0.071, excluding zero). Whether it is *operationally* useful needs the owner's threshold (CHK-001) — that is an open business item, and the honest answer.
- **What next?** Stabilize Track A (W-026), write a new test pre-registration with holiday-date and rush-hour slices (the regime analysis says those slices matter), optionally retrain on the reduced input set (EXP-039 shows several inputs are free to drop), then unseal the test once.
