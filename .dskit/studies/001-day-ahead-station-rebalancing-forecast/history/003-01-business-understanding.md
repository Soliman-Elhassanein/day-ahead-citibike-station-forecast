<!-- History entry: 003; IBM step: 01; Created: 2026-11-30T04:37:50+00:00; Reason: Owner approved a simpler, probability-based framing that replaces the earlier proposals. -->

# 01 — Business Understanding: Day-ahead station rebalancing forecast

Status: Approved by the project owner on 2026-11-30, with open items marked `[TODO]`.
Replaces entry 001. Proposals in earlier entries are not adopted unless repeated here.

## Business Context

- Situation and domain: Station-based bike sharing, using Citi Bike data for New York. (*from stakeholder*, *observed*)
- Problem or opportunity: Anticipate when a station will have a shortage or an overflow, so action can be planned a day ahead. (*from stakeholder*)
- Current decision or process: [TODO: not decided or not known]
- Why the issue matters now: Coursework. (*from stakeholder*, approved principle) [TODO: further motivation]

## Stakeholders and Decisions

| Stakeholder | Role | Decision or action informed | Value expected |
|---|---|---|---|
| Operator (*from stakeholder*) | Plans interventions | Whether to add or remove bikes, at which station and hour | Action before a shortage or overflow occurs |

## Objectives and Success

- Business objective: At midnight, predict which stations will need action during the next 24 hours, and when. (*from stakeholder*)
- Observable outcome: Per station and hour: shortage or overflow, its probability, and the action. (*from stakeholder*)
  - Shortage: the station has no bikes available. Action: add bikes.
  - Overflow: the station has no free docks. Action: remove bikes.
  - These observable definitions were chosen by the owner on 2026-11-30 over estimating unmet need. (*from stakeholder*) An hour counts as shortage or overflow if any status reading in that hour shows no bikes or no free docks respectively (owner decision, 2026-11-30).
- Alert rule: raised when the predicted probability of shortage or overflow shows that action is needed. (*from stakeholder*) The cut-off is set later from results on data not used for training, may differ for shortage and overflow, and is fixed before the final test (owner decision, 2026-11-30). [TODO: cut-off values and the rule for choosing them]
- Current baseline: [TODO: not decided]
- Success threshold and decision rule: [TODO: not decided]
- Deadline or decision cadence: Once per day at midnight, for all 24 following hours. (*from stakeholder*) [TODO: project deadline]

## Scope and Constraints

- Population and unit of interest: Station by hour. (*from stakeholder*)
- Included: Day-ahead probability of shortage and overflow, and the resulting action. (*from stakeholder*)
- Excluded: Truck routes, staff scheduling and same-day updates. (*from stakeholder*)
- Intended use: Advice to operators; coursework only. (*from stakeholder*)
- Prohibited use: Live operational use; use of rider details. (*from stakeholder*)
- Privacy, fairness, safety, legal, time, or cost constraints: Credit data sources and keep raw data out of Git. (*from stakeholder*) [TODO: licence review, time limits and other constraints]

## Assumptions and Open Questions

- Unmet need is not directly observed: an empty station records no further departures and a full one accepts no returns. Empty and full stations are observable; estimating unmet need requires assumptions. (*observed* data limitation)
- Data on device: trips June 2013 to December 2020, and station status from 2016-09-18 to December 2020, with gaps; capacity is recorded from August 2019. (*observed*; fingerprints in `artifacts/manifest.md`)
- [TODO: station scope]
- Not decided: priority is deliberately not part of the output. (*from stakeholder*)

## Evidence Provenance

Material claims are marked *from stakeholder*, *from domain documentation*,
*observed*, or *inferred*.
