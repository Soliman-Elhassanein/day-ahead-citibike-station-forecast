# Visualizations

Standalone HTML pages. Open them in a browser; they need no server or internet connection.

| File | Contents | Covers |
|---|---|---|
| `pipeline-overview.html` | Diagram of the Spark GPU pipeline (data build, GPU training, validation and the sealed test gate), the validation results table, and a dictionary of all 17 inputs, the 2 targets and the non-input keys | EXP-032 to EXP-036, snapshot of 2026-12-05 |
| `model-architecture.html` | The champion NB network: shape, forecast construction, and why the median wins | Spark GPU models, snapshot of 2026-12-14 |
| `presentation.html` / `.pdf` | 19-slide course deck for the day-ahead forecasting project | Study 001, snapshot of 2026-12-14 |
| `spark-mllib-presentation.html` / `.pdf` | 11-slide deck for the Spark MLlib partition assignment (question, data, controls, measurement, results, Spark evidence, conclusion) | Study 002 EXP-001/EXP-002, snapshot of 2026-12-16 |

The page was first made in an Orca chat on 2026-12-05. Before it was added here on 2026-12-07, it was checked against the reports, and three statements were corrected: the date-split leakage note, the station-file years and which inputs can be missing.

Feature-importance figures (EXP-037 to EXP-042) are PNG files in `reports/modeling/feature_importance/figures/`.
