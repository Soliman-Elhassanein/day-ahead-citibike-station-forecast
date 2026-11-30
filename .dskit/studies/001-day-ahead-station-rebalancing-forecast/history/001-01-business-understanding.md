<!-- History entry: 001; IBM step: 01; Created: 2026-11-29T19:36:15+00:00; Reason: Study created. -->

# 01 — Business Understanding: Day-ahead station rebalancing forecast

Status: Draft. Items marked `[TODO: ...]` need the project owner.

## Business Context

- Situation and domain: Station-based bike sharing; stations can run short of bikes or become overcrowded. (*from stakeholder*) The project data is Citi Bike trip history for New York. (*observed*)
- Problem or opportunity: Imbalances should be anticipated before they occur, so operators can plan bike additions and removals a day ahead. (*from stakeholder*)
- Current decision or process: [TODO: how rebalancing is decided today, or state that this is unknown / out of scope]
- Why the issue matters now: [TODO: course or project motivation]

## Stakeholders and Decisions

| Stakeholder | Role | Decision or action informed | Value expected |
|---|---|---|---|
| Rebalancing operator (*from stakeholder*) | Plans interventions and allocates resources | Which stations, which hours, add or remove bikes | Fewer shortages and overcrowded stations; planned resource use |
| [TODO: project owner / course assessor] | [TODO] | [TODO] | [TODO] |

## Objectives and Success

- Business objective: Day-ahead plan of which stations need rebalancing, at which hours, and whether to add or remove bikes. (*from stakeholder*)
- Observable outcome: For each station and each of the next 24 hours, predicted bike inventory compared with a lower and an upper threshold. (*from stakeholder*)
- Current baseline: [TODO: operational baseline unknown]. Analytic baselines are proposed in stage 02. (*inferred*)
- Success threshold and decision rule: Proposed, not approved: on the sealed test period, (a) mean absolute error of the predicted inventory change since 00:00 is at least 10% lower than the best baseline, and (b) alert F1 is higher than the best baseline. (*inferred*) [TODO: approve or change]
- Deadline or decision cadence: Once per day at 00:00, forecasting all 24 following hours at once. (*from stakeholder*) [TODO: project deadline]

## Scope and Constraints

- Population and unit of interest: Station × hour. (*from stakeholder*)
- Included: Hourly inventory forecasts for each station from the previous 14 days of history; add/remove alerts. (*from stakeholder*)
- Excluded: Intraday re-forecasting as new observations arrive. (*from stakeholder*) Vehicle routing and crew scheduling. (*inferred*) [TODO: confirm]
- Intended use: Proactive day-ahead rebalancing planning. (*from stakeholder*)
- Prohibited use: [TODO]. Proposed: no profiling of individual riders; rider age and gender are not used. (*inferred*)
- Privacy, fairness, safety, legal, time, or cost constraints: [TODO: data licence terms not yet reviewed; fairness expectations across neighbourhoods; compute and time limits]

## Thresholds

- Each station has a lower threshold (below it, add bikes) and an upper threshold (above it, remove bikes). (*from stakeholder*)
- Proposed default: lower = 20% and upper = 80% of station capacity. (*inferred*) [TODO: approve or supply per-station values]

## Assumptions and Open Questions

- The trip files contain rides only: no bike inventory and no station capacity. (*observed*, processed schema in `notebooks/citibike.ipynb`)
- The live station feed `https://gbfs.citibikenyc.com/gbfs/en/station_information.json` and `station_status.json` listed 2,519 stations with capacity (minimum 0, median 23, maximum 123) and current bike counts. (*observed* 2026-11-29 19:36 UTC)
- Historical station status for 2016-09-18 to 2020-12-31 is downloaded from the third-party Kaggle archive `rosenthal/citi-bike-stations` (CC BY 4.0). This replaces the earlier note that no archive was found. (*observed* 2026-11-29)
- No inventory before 2016-09-18; capacity absent before August 2019; poll times accurate only to the hour before August 2019; large gaps in June-September 2017 and January 2018. (*observed*)
- Start-station ID matches in today's feed cover 85.0% of 2020 trips and 0.0% of 2019 trips; name matches cover 82.5% and 78.9%. (*observed* 2026-11-29)
- [TODO: which stations are in scope, all or a subset]

## Evidence Provenance

Material claims are marked *from stakeholder*, *from domain documentation*,
*observed*, or *inferred*.
