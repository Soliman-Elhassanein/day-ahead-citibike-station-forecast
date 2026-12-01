<!-- History entry: 019; IBM step: 02; Created: 2026-12-01T13:19:44+00:00; Reason: Owner decided to treat the study as a large-data project using Apache Spark; record the processing constraint in the analytic approach. -->

# 02 — Analytic Approach: Day-ahead station rebalancing forecast

Status: Forecast framing approved by the project owner on 2026-11-30; Apache Spark processing requirement added by the owner on 2026-12-01. Open items remain marked `[TODO]`.
This entry supersedes 004 by adding the processing requirement. The unapproved model families, baselines, measures, data splits and fixed thresholds from entry 002 remain unadopted.

## Question Translation

- Business question: Which stations will need action during the next 24 hours, when, and whether bikes should be added or removed? (*from stakeholder*)
- Analytic question: For each station and each of the next 24 hours, what is the probability of shortage or overflow? (*from stakeholder*)
- Unit of analysis: Station by forecast day by hour.
- Required output: Station, hour, shortage or overflow, probability, and action. (*from stakeholder*)

## Approach

- Approach type (descriptive, diagnostic, predictive, prescriptive, causal,
  forecasting, experimental, or mixed): Probabilistic forecasting. (*from stakeholder*)
- Why this approach fits the decision: A probability for each coming hour supports acting before the problem occurs. (*inferred*)
- Forecast timing: All 24 hours are predicted together at midnight, with no same-day updates. (*from stakeholder*)
- Inputs: Previous 14 days of inventory and trips, plus calendar and station capacity. (*from stakeholder*) Only information available before midnight is used.
- Candidate method families: [TODO: model not decided]
- Why a simpler approach is or is not sufficient: [TODO: not decided]

## Evidence Design

- Comparison or baseline: [TODO: not decided]
- Primary measure: [TODO: not decided]
- Guardrail measures: [TODO: not decided]
- Uncertainty method: [TODO: not decided]
- Validation strategy: [TODO: training, validation and test periods not decided]
- Predeclared subgroups or slices: [TODO: not decided]

## Assumptions and Identifiability

- Outcome definition: shortage means no bikes available; overflow means no free docks. Chosen by the owner on 2026-11-30. (*from stakeholder*) An hour counts if any status reading in it shows the state (owner decision, 2026-11-30). In August 2019 this marked 18.7% of station-hours as shortage and 10.3% as overflow. (*observed*)
- Assumptions required for the claim: Empty and full states are used as the observable outcome; the amount of unmet need is not measured. Recorded states include operators' usual bike movements. (*observed* data limitation) [TODO: further assumptions]
- Association or causal interpretation: [TODO: not decided]
- Conditions that would falsify the approach: [TODO: not decided]

## Decision Gate

- Minimum evidence to continue: [TODO: not decided]
- Alert cut-off: set from results on data not used for training, possibly different for shortage and overflow, and fixed before the final test (owner decision, 2026-11-30).
- Blocking unknowns: [TODO: probability cut-off values, success criteria, evaluation measures, model, baselines, data periods, station scope and project deadline]


## Large-Data Processing Decision

- Owner decision (2026-12-01): treat the project as a large-data project and use Apache Spark. (*from stakeholder*)
- Spark will perform full-scale trip/status ingestion, quality summaries, station/time joins, hourly aggregation, and feature construction. Use Spark DataFrames and SQL; PySpark is the working interface given the existing Python project. (*implementation choice*)
- Proposed pipeline: immutable raw ZIP/CSV and Parquet sources → schema-checked Spark reads → curated Parquet → station-hour tables → leakage-safe features → training/evaluation inputs. This is a plan, not an implemented pipeline. (*proposed*)
- Preserve original source values, collection timestamps, station IDs and provenance; resolve identities and UTC/New York time semantics before joining. Read every CSV member in multi-part trip ZIPs through an explicit extraction/ingestion step; storage and partition choices will be tested during implementation. (*implementation requirements*)
- Quality checks and target construction must run at dataset scale. Unobserved station-hours remain unknown; any empty/full reading within an observed hour defines the existing owner-approved hourly outcome. Features use only information available before midnight.
- Driver-side work is limited to explicitly bounded samples and aggregates. Full data must not be materialized using unbounded collect() or toPandas(). Execution should record source fingerprints, schemas, row counts, versioned code and Spark runtime/resource configuration.
- Existing notebooks have not been migrated. No Spark runtime was installed or verified as part of this decision record; requirements.txt is unchanged.
- Local execution versus a multi-machine cluster, Java/Python/Spark versions, resource limits and orchestration are unresolved setup choices. No cloud deployment or spending was requested.
- This processing decision does not select the forecasting model, require Spark MLlib, or resolve evaluation periods, baselines, alert cutoffs or success criteria.

## Exact Next Action

Inspect available Java/Python, CPU, RAM and storage; select and pin a compatible PySpark runtime, then validate a bounded read/aggregation of existing station Parquet before implementing the full coverage audit in Spark.
