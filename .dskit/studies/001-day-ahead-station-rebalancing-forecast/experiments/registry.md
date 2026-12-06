# Experiment Registry — Day-ahead station rebalancing forecast

Append every analytical attempt, including failed, abandoned, and unfavorable
ones. Create records with `dskit experiment "<title>"`.

| ID | Status | Hypothesis or question | Primary measure | Result | Record |
|---|---|---|---|---|---|
| EXP-001 | Completed | Expanded-data coverage and observable outcomes in Spark | Counts, coverage and measurement quality | 3.900B station records; 340.909M trip rows; 129.925M observed station-hours; checks passed | [EXP-001.md](EXP-001.md) |
| EXP-002 | Completed | Infer candidate bike additions and removals | Poll-to-poll inventory residuals | 70 additions and 6 removals in the strict one-week screen | [EXP-002.md](EXP-002.md) |
| EXP-003 | Completed | Test inventory residuals and legacy bike gaps across the archives | Counts and coverage by year | 55,020 strict intervals; eight July reports checked; pilot reproduced | [EXP-003.md](EXP-003.md) |
| EXP-004 | Completed | Reconcile mapped trip endpoints with hourly status | Count conservation and mapping coverage | 53,267 station-hour keys and 306,794 matched endpoints reconciled | [EXP-004.md](EXP-004.md) |

| EXP-005 | Completed | Publish the retrospective NYC station-hour Parquet splits | Key, date, flow and history checks | 65,600,025 unique keys, three verified splits and independent DuckDB checks | [EXP-005.md](EXP-005.md) |
| EXP-006 | Completed | Randomize whole forecast dates across years | Date isolation and content checks | 65,600,025 rows retained across three random splits | [EXP-006.md](EXP-006.md) |

| EXP-007 | Completed | Aggregate Open Bus station observations and check overlap | Count conservation, station-hour uniqueness and clock alignment | 14,911,351 unique station-hours. | [EXP-007.md](EXP-007.md) |
| EXP-008 | Completed | Verify calendar feature revision in the seeded training snapshot | Split and calendar agreement | 65,600,025 rows retained. Calendar checks passed. | [EXP-008.md](EXP-008.md) |
| EXP-009 | Completed | Verify the training export without date and UTC timestamp columns | Shared schema, counts and row hashes by split | 65,600,025 rows retained. | [EXP-009.md](EXP-009.md) |
| EXP-010 | Completed | Run the retrospective representation and count-model screening grid | Mean validation MAE | 18 runs. History benchmark 1.3492, best fitted candidate 1.3596. | [EXP-010.md](EXP-010.md) |
| EXP-011 | Completed | Verify the training export with known trip counts | Split counts, complete targets, row hashes | 63,787,869 rows retained and 1,812,156 removed. | [EXP-011.md](EXP-011.md) |
| EXP-012 | Completed | Train shortlisted count models on all v005 training rows | Mean validation MAE | XGBoost 1.35515, four-week benchmark 1.35886, neural network 1.38104. | [EXP-012.md](EXP-012.md) |
| EXP-013 | Completed | Train the 64-64-64 count network on all v005 training rows | Mean validation MAE | 1.38728 versus 1.38104 for the 64–32 network. | [EXP-013.md](EXP-013.md) |
| EXP-014 | Failed | First full-data grid attempt with L-BFGS | Poisson convergence | Invalid matrix-multiplication warnings and one iteration per target. | [EXP-014.md](EXP-014.md) |
| EXP-015 | Failed | Full grid with Newton-Cholesky Poisson regression | Full fit and checkpoint reload | Uncompressed Poisson fit completed. Reduced neural checkpoint reload failed on input width. | [EXP-015.md](EXP-015.md) |
| EXP-016 | Completed | Complete the full grid after correcting reduced-width checkpoints | Mean validation MAE | All 20 reduced fits completed. SAE 64–32 led at 1.36025. | [EXP-016.md](EXP-016.md) |
| EXP-017 | Completed | Verify the uncompressed Poisson fit at double precision | Full-data penalized gradient and validation MAE | All final gradient magnitudes below 0.001. Full 24-cell table verified. | [EXP-017.md](EXP-017.md) |

Allowed statuses: `Planned`, `Running`, `Completed`, `Failed`, `Abandoned`.
| EXP-018 | Completed | Neural log-link Poisson with cosine LR and best-val checkpointing (64-32) | Mean validation MAE | `1.36001` MAE (`+0.00114` vs baseline), `2.59939` RMSE, `+0.02985` bias at epoch 4 | [EXP-018.md](EXP-018.md) |
| EXP-019 | Completed | Neural feature engineering: missingness flags, log1p scaling, zero flags, calendar embeddings (64-32) | Mean validation MAE | **`1.35149` MAE (`-0.00737` vs baseline)**, beats XGBoost (`1.35515`), `2.59502` RMSE, `+0.00582` bias at epoch 1 | [EXP-019.md](EXP-019.md) |
| EXP-020 | Completed | Neural feature-engineered wider normalized MLP (256-128-64) | Mean validation MAE | `1.36966` MAE (`+0.01080` vs baseline), `2.62608` RMSE; overfit 956 train calendar dates | [EXP-020.md](EXP-020.md) |
| EXP-021 | Completed | Date-safe two-tower residual-anchor Tabular ResNet under Poisson NLL | Mean validation MAE | `1.35679` MAE (`-0.00208`), `2.60898` RMSE; exact median `1.28466`; `CalendarTower` overfit after step 0.5 | [EXP-021.md](EXP-021.md) |
| EXP-022 | Completed | Periodic numerical embeddings (PLR) + date-safe residual Tabular ResNet under Poisson NLL | Mean validation MAE | `1.35802` MAE (`-0.00084`), `2.60607` RMSE; exact median `1.28490`; peaked step 0.5 | [EXP-022.md](EXP-022.md) |
| EXP-023 | Completed | Deep & Cross v2 (DCN-v2) + date-safe residual Tabular ResNet under Poisson NLL | Mean validation MAE | Best Branch 2 backbone (`val_loss 1.54839`, `1.35576` MAE, `1.40255` holiday MAE, median `1.28185`); zeroing `CalendarTower` lowered MAE to `1.34599` | [EXP-023.md](EXP-023.md) |
| EXP-024 | Completed | Clean 5-flag linear calendar DCN-ResNet Poisson control (mean and exact median) | Mean validation MAE | **`1.35109` MAE (`-0.00777`)**, `2.58989` RMSE, `+0.01288` bias (beats XGBoost on MAE, RMSE, empty, full); exact median `1.27769` | [EXP-024.md](EXP-024.md) |
| EXP-025 | Completed | Negative Binomial distributional DCN-ResNet (mean and exact median decoding) | Mean validation MAE & NLL | `1.43112` NLL, `1.35230` mean MAE, **`2.58790` RMSE**; **`nb_exact_median` `1.26938` MAE (`-0.08948`)** | [EXP-025.md](EXP-025.md) |
| EXP-026 | Completed | Zero-Inflated Negative Binomial (ZINB) distributional DCN-ResNet (mean and exact median) | Mean validation MAE & NLL | **`1.42747` NLL** (best likelihood), `1.35345` mean MAE, `2.59179` RMSE; `zinb_exact_median` `1.26953` MAE | [EXP-026.md](EXP-026.md) |
| EXP-027 | Completed | Direct L1 (MAE) count-space residual DCN-ResNet | Mean validation MAE | **`1.27896` MAE (`-0.07990`)**, `2.62777` RMSE, `-0.31308` bias, `1.42938` empty MAE, `1.55591` full MAE | [EXP-027.md](EXP-027.md) |
| EXP-028 | Completed | SmoothL1 / Huber loss ablation (beta 0.5 and 2.0) on cleaned DCN-ResNet | Mean MAE / RMSE / Bias | `beta=0.5`: `1.30557` MAE (`2.60993` RMSE); `beta=2.0`: `1.33280` MAE (`2.59810` RMSE) | [EXP-028.md](EXP-028.md) |
| EXP-029 | Completed | Joint end-to-end sparse autoencoder bottleneck vs full-feature cleaned DCN-ResNet | Mean validation MAE | **`1.34812` MAE (`-0.01075` vs baseline)**, `2.58647` RMSE, `-0.01982` bias; stable across steps 2–5 | [EXP-029.md](EXP-029.md) |
| EXP-030 | Completed | Extra-column ablation adding departure and arrival weeks observed (19 features) | Mean validation MAE (19f) | Negligible change: Track A `1.35124` (`+0.00015` vs 17f), L1 `1.27803` (`-0.00093` vs 17f) | [EXP-030.md](EXP-030.md) |
| EXP-031 | Completed | Three-seed stability check and ensemble for top mean-calibrated and direct-L1 17-feature neural networks | Seed `mean ± std` & Ensemble MAE | Track A seeds `1.34915±0.00171` -> **3-seed ens `1.34738` MAE (`2.58295` RMSE, `+0.00006` bias)** / exact median `1.27449`; L1 seeds `1.28005±0.00163` -> ens `1.27693` MAE | [EXP-031.md](EXP-031.md) |
| EXP-032 | Completed | Spark builds v006 and train-only normalization statistics | Exact count match; stat rel. diff | v005 rows/dates/totals matched exactly; Spark stats = NumPy stats (max rel. diff `2.7e-14`) | [EXP-032.md](EXP-032.md) |
| EXP-033 | Completed | Spark GPU scorer parity and date-clustered validation uncertainty | Mean MAE + 204-date bootstrap CI | Parity exact (EXP-031 diff `8.5e-9`, EXP-025 identical). Only medians beat four-week with CI < 0 (NB median Δ `[-0.109, -0.071]`); all mean models' CIs include 0 | [EXP-033.md](EXP-033.md) |
| EXP-034 | Completed | TorchDistributor GPU retraining of Track A and Track B networks | Validation mean MAE | RTX 5070 Ti via TorchDistributor, 4 runs in 261 s. Track A ens **`1.35217`** (bias `+0.030`; did not reproduce 1.34738); NB median **`1.26967`** (reproduced) | [EXP-034.md](EXP-034.md) |
| EXP-035 | Completed | xgboost.spark GPU Poisson comparator | Validation mean MAE | `cuda:0` boosters; `1.35417` MAE (`2.58351` RMSE, `+0.01355` bias) | [EXP-035.md](EXP-035.md) |
| EXP-036 | Blocked | Pre-registered single test scoring of Spark-trained models | Test mean MAE + date CI | Not run: Track A unseal condition failed (`1.35217` > `1.34938`); test stays sealed | [EXP-036.md](EXP-036.md) |
| EXP-037 | Planned | Feature importance of the Spark-trained models on validation (permutation and XGBoost TreeSHAP) | [TODO] | Not run | [EXP-037.md](EXP-037.md) |
| EXP-037 | Completed | Which inputs do the Spark-trained models rely on? | Permutation MAE rise (date CI); XGBoost gain/TreeSHAP | Four-week history carries +1.93 to +2.08 MAE (each direction's own mean ~0.86-0.95); all calendar +0.07 to +0.10; hour is the top calendar input; `is_weekend` unused by XGBoost; NN never reads `days_since_previous_*` | [EXP-037.md](EXP-037.md) |
