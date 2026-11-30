<!-- History entry: 002; IBM step: 02; Created: 2026-11-29T19:37:11+00:00; Reason: Business objective stated by the project owner; drafting the analytic approach with open items marked. -->

# 02 — Analytic Approach: Day-ahead station rebalancing forecast

Status: Draft. Everything here is proposed (*inferred*) unless marked otherwise. No results have been seen.

## Question Translation

- Business question: Which stations will need rebalancing tomorrow, when, and in which direction? (*from stakeholder*)
- Analytic question: Using information available at 00:00 (history of the previous 14 days), what is each station's bike inventory at the end of each of the next 24 hours? (*from stakeholder*)
- Unit of analysis: Station × forecast day × horizon hour 1–24.
- Required output: Per station and hour: predicted inventory, lower and upper threshold, action (add / remove / none), and number of bikes needed to return to the midpoint of the two thresholds.

## Approach

- Approach type: Multi-step time-series forecasting (predictive) followed by a threshold rule. All 24 horizons are produced at once with no intraday updates. (*from stakeholder*)
- Why this approach fits the decision: Operators need hour-level warnings before the day starts.
- Proposed target: hourly arrivals and departures per station, converted to inventory:
  `inventory(s, h) = inventory(s, 00:00) + sum over k <= h of [arrivals(s, k) - departures(s, k)]`.
  The 00:00 inventory is an observed input at forecast time. The result is not clipped to [0, capacity] before the alert rule, so unmet demand stays visible. [TODO: approve this target, or require direct inventory forecasting]
- Reasons for the flow target: trip history can train it without historical inventory; it describes demand if nobody intervenes, whereas observed historical inventory includes operators' past rebalancing.
- Alternative: forecast inventory directly. Inventory history from September 2016 is now available (*observed*), but it includes operators' interventions.
- Candidate method families: seasonal baselines; global gradient-boosted trees across stations with one model per horizon or horizon as a feature; global neural sequence models over the 14-day window.
- Allowed inputs: station flows from the previous 14 days; calendar fields for the forecast day; station attributes known at 00:00. Weather forecasts are not in the stated scope.
- Why a simpler approach is or is not sufficient: Not known until baselines are evaluated.

## Evidence Design

- Comparison or baseline: (B1) same station and hour one week earlier; (B2) mean for the same station and hour of week over the previous 14 days; (B3) inventory stays at its 00:00 value.
- Primary measure: Mean absolute error of predicted cumulative net flow (inventory change since 00:00) over station-hours.
- Guardrail measures: MAE of hourly arrivals and departures; alert precision, recall and F1 per direction; error in the hour of the first threshold breach; share of stations worse than the best baseline. [TODO: relative cost of a missed shortage versus a false alarm]
- Uncertainty method: Block bootstrap over whole forecast days for confidence intervals on measure differences.
- Validation strategy: Chronological split with daily 00:00 forecast origins; the final test period is sealed until the method is fixed. Data on device covers June 2013 – December 2020, with inventory from 18 September 2016. [TODO: approve train, validation and test periods, considering the 2020 pandemic disruption, the 2017-2018 gaps and capacity starting August 2019]
- Leakage rules: features use only events timestamped before the forecast origin; transforms are fitted on training data only; station list and capacity are those known at the origin.
- Predeclared subgroups or slices: horizon hour; weekday versus weekend; month; borough; station volume group.

## Inventory and Threshold Evaluation

- Flow forecasts can be evaluated on trip data alone.
- Alert accuracy is evaluated against the downloaded station status history; hours without snapshots are excluded and counted.
- Capacity is taken from the status history from August 2019. [TODO: rule for earlier periods; bikes plus empty docks is an approximation]

## Assumptions and Identifiability

- Assumptions required for the claim: recorded trips approximate demand; net trip flow explains inventory change between interventions.
- Known violations: an empty station records no departures and a full one no arrivals, so demand is censored; bikes can also be moved by operators or disabled without a trip.
- Operational assumption: the previous 14 days of trips are available at 00:00. Public trip files are published monthly, so this study is a backtest unless a live trip source exists.
- Association or causal interpretation: Predictive only; no causal claim about the effect of rebalancing.
- Conditions that would falsify the approach: no improvement over the best baseline on validation; flow-derived inventory differs materially from observed snapshots.

## Decision Gate

- Minimum evidence to continue: inventory data source, target, thresholds and success rule approved by the project owner.
- Blocking unknowns: [TODO: data period and split]; [TODO: station scope]; [TODO: project deadline and course requirements]
