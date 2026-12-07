<!-- History entry: 043; IBM step: 08; Created: 2026-12-06T23:58:55+00:00; Reason: Evaluate feature importance of the Spark-trained models across six methods (EXP-037..042) -->

# 08 — Evaluation: Day-ahead station rebalancing forecast

Status: Completed

This entry evaluates which inputs the shortlisted Spark-trained models use, and how much each input is worth. It uses six methods from the feature-importance literature (EXP-037 to EXP-042). A literature survey by an Orca research worker (Antigravity) chose them, and the owner asked for all of them on 2026-12-06. Every run used v006 (ART-058). The test split was not read. No model, feature or success rule changed.

Models examined: Track B NB median (EXP-034, shortlisted), Track A Poisson ensemble and its three seeds (EXP-034), and XGBoost (EXP-035). Uncertainty comes from 2,000 resamples of whole validation dates (seed 42) unless noted otherwise.

## Methods and the question each answers

| Experiment | Method | Question | Scale |
|---|---|---|---|
| EXP-037 | Marginal permutation (Breiman 2001; Fisher et al. 2019) and XGBoost gain/TreeSHAP | What does the trained model rely on? | All 9.49M validation rows |
| EXP-038 | Conditional permutation (Chamma et al. 2023) | What does each input add beyond the other 16? | All rows; 17 GPU auxiliary models |
| EXP-039 | Drop-group retraining, LOCO (Lei et al. 2018; Williamson et al. 2023) | What is lost if the model is retrained without the group? | 20 networks + 20 boosters retrained on 44.6M rows |
| EXP-040 | ALE (Apley & Zhu 2020) and TreeSHAP interactions (Lundberg et al. 2020) | What shape and direction does each effect have? Which inputs interact? | 948k-row sample |
| EXP-041 | SAGE (Covert, Lundberg & Lee 2020) | What share of the loss reduction does each input earn, with credit shared fairly? | 16,923 rows × 128 background |
| EXP-042 | Permutation by regime, and rank agreement across models and seeds | Where do inputs matter, and are rankings stable? | All rows, 19 regimes, 6 model columns |

## Results Against Objectives

Track B (the shortlisted model). Values are MAE change in trips per station-hour; the full model's MAE is 1.270.

| Input or group | Marginal permutation (037) | Conditional permutation (038) | Retrained without it (039) | SAGE (041) | On holidays (042) |
|---|---:|---:|---:|---:|---:|
| four-week history (4) | `+1.927` | — | `+0.919` | `1.294` (two groups) | `+1.356` |
| `departures_mean_4w` | `+0.947` | `+0.117` | — | `0.696` | — |
| `arrivals_mean_4w` | `+0.878` | `+0.117` | — | `0.634` | — |
| all calendar (13) | `+0.092` | — | `+0.017` | about `0.07` | `+0.234` |
| hour | `+0.053` | `+0.032` | `+0.004` | `0.056` | `+0.182` |
| month | `+0.038` | `+0.003` | `+0.007` (n.s.) | `0.010` | `+0.151` |
| federal holidays (2) | `+0.010` | `+0.003` | in distances: `+0.004` (n.s.) | `0.002` (n.s.) | **`+0.347`** |
| weekday + weekend (2) | `+0.011` | `≈0` | `−0.005` (n.s.) | `0.004` | `+0.322` |
| history variances (2) | `+0.013` each | `+0.002` each | `+0.000` | `−0.018` each (single); in history groups | `+0.003` |
| `is_weekend` | `+0.003` | `0` | `−0.003` (n.s.) | `0.001` (n.s.) | — |
| four `days_since_previous_*` | `0` | `0` | `0` | `0` | — |

n.s. = 95% interval includes 0. Seed-to-seed noise for retraining is 0.006 (EXP-039).

The methods agree on the ranking:

1. **The four-week same-slot history is the model.** Permuted, it costs about +1.9 MAE. Retrained without it, it costs about +0.9 to +1.2. SAGE gives it about 95% of the attainable loss reduction. ALE shows a near-linear effect (+1 trip per +1 history trip).
2. **Hour of day is the only calendar input with clear unique value.** Conditional permutation (+0.03), SAGE (0.04–0.07) and every model's top 3 (EXP-042) agree. Retraining recovers most of it from the hour-matched history (+0.004 to +0.007 lost).
3. **The other calendar inputs are largely redundant on average.** Month, weekday and the distances can mostly be rebuilt from each other (month R² 0.998 from the distances) and from the history. All 13 calendar inputs together are worth only 0.017–0.025 after retraining.
4. **Small on average, but large where they apply.** On the 3 validation holidays, the holiday and weekday inputs are each worth about 0.32–0.35 MAE (26% of holiday error). The overall averages hide this because holidays are about 1.5% of rows.
5. **Unused or removable inputs:** `is_weekend` (duplicates `day_of_week`), the four `days_since_previous_*` (unread by the networks, and dropping them does not hurt XGBoost), and for Track B the variances. None of them costs accuracy when dropped (EXP-039).

## Business Evaluation

- Result against the business success threshold: No business threshold is set (CHK-001 pending). This evaluation does not change any candidate's score.
- Expected value and error costs: Not quantified.
- Fitness for intended use: The forecasts are driven mainly by recent station history, with hour of day and holiday or break days as the main calendar adjustments. Operators can read a forecast as "the last four weeks at this slot, adjusted down on holidays, school breaks and late-autumn months".
- Stakeholder interpretation: The model will be least reliable where recent history is missing or misleading. That covers new or relocated stations (66,735 validation rows lack history) and the first days of holidays and breaks. Holiday-day errors should be reported separately in any test pre-registration.

## Analytic Evaluation

- Final-partition result: Not run; the test split stays sealed.
- Robustness across repetitions, time, or samples: Track A seeds give almost identical rankings (Spearman 0.95–0.99). Model families agree on the top 3, but order the small inputs differently (Spearman 0.37–0.72). Retraining seed noise (0.006) is larger than most single-group retraining effects.
- Subgroup and fairness findings: Importance differs by regime (EXP-042): rush hours depend more on every input, nights depend almost only on history, and holidays depend strongly on holiday and weekday inputs.
- Error analysis: The Nov–Dec ALE (−0.65 trips) shows the four-week history lags seasonal decline; month corrects for it. The networks treat calendar events as on/off on the day; XGBoost also uses graded distances to events.
- Calibration, sensitivity, or sanity checks: Unchanged scores reproduce EXP-033/034/035 exactly. EXP-042 reproduces EXP-037 to 1e-10. SAGE values sum to the loss gap within 4e-10. Inputs the networks do not read get exactly zero from every method.

## Limitations and Risks

- Validation dates are a random sample of 2023–2026 (random-date split). Importance under forward-in-time drift is not measured (CHK-003 still open).
- Only 3 holiday dates in validation, so holiday-regime intervals are wide.
- Marginal permutation and single-input SAGE create impossible input combinations for linked inputs. The conditional, group and retraining results are the reliable view for linked inputs.
- Runs were interrupted by a chained-UDF hang, a GPU memory clash with another project, and two hour-key bugs. All were fixed, and affected passes were recomputed (EXP-042, EXP-039 Failures).

## Evaluation Decision

- No change to the shortlisted model or the sealed test plan.
- Record a reduced-input retraining experiment as a thought (not approved work): two means, two variances, hour, month, and the five "active today" flags, against the full model with several seeds and a pre-registered rule.
- Add holiday-date and rush-hour error slices to the next test pre-registration (W-026 follow-up).
