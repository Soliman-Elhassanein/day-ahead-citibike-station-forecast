<!-- History entry: 004; IBM step: 02; Created: 2026-11-30T04:38:06+00:00; Reason: Recording the approved analytic approach for the probability-based framing. -->

# 02 — Analytic Approach: Day-ahead station rebalancing forecast

Status: Approved by the project owner on 2026-11-30, with open items marked `[TODO]`.
Replaces entry 002. Its proposed target, model families, baselines, measures, data
split and fixed thresholds are not adopted.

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
