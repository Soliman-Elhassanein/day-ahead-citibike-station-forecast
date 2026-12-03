<!-- History entry: 036; IBM step: 08; Created: 2026-12-03T11:04:43+00:00; Reason: Compare both neural architectures on full validation -->

# 08 — Evaluation: Three-layer neural count forecast

| Method | Parameters | Departure MAE | Arrival MAE | Mean MAE |
|---|---:|---:|---:|---:|
| Four-week history | — | 1.36167 | 1.35606 | 1.35886 |
| 64–32 network | 3,298 | 1.38076 | 1.38132 | 1.38104 |
| 64–64–64 network | 9,602 | 1.38675 | 1.38781 | 1.38728 |

EXP-013 used all 44,618,527 training rows and the same 9,494,606 validation rows as EXP-012. The three-layer network increased overall MAE by 0.00624 (0.45%). Empty-hour mean MAE increased from 1.62214 to 1.63068, and full-hour MAE went from 1.72264 to 1.72964. Both target RMSE values also increased. The history benchmark retained the lowest mean MAE of the three.

Keep the original network as the better neural result under this five-epoch, single-seed comparison. The separate test split stayed sealed, and uncertainty across dates remains open.
