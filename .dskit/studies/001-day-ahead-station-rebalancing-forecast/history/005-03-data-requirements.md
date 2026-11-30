<!-- History entry: 005; IBM step: 03; Created: 2026-11-30T05:02:46+00:00; Reason: Owner asked for step 3; stages 1 and 2 still have open items. -->

# 03 — Data Requirements: Day-ahead station rebalancing forecast

Status: Draft. Items marked `[TODO]` are not decided. Written after the data was
downloaded, so these requirements still have to be checked against it in stage 04.

## Required Data Concepts

| Concept | Definition | Granularity | Time requirement | Required quality |
|---|---|---|---|---|
| Bikes available | Bikes that can be rented (`num_bikes_available`) | Station, each status reading | Previous 14 days as input; forecast hours as outcome | [TODO: minimum readings per hour and coverage] |
| Free docks | Empty docks that can accept a bike (`num_docks_available`) | Station, each status reading | Previous 14 days as input; forecast hours as outcome | [TODO: minimum readings per hour and coverage] |
| Trips | Start and end time and station of each ride | One row per trip | Previous 14 days | [TODO: completeness and station matching] |
| Station capacity | Recorded number of docks (`capacity`) | Station over time | Value known before the forecast time | [TODO: rule where capacity is missing] |
| Calendar | Date and hour attributes of the forecast period | Hour | Known in advance | [TODO: fields and any holiday source] |

## Population, Outcome, and Timing

- Target population: Citi Bike stations in New York. [TODO: station inclusion rule, including depot, test and non-operating stations]
- Unit of observation: Station by forecast day by hour (hours 1 to 24).
- Outcome/target definition: Two outcomes per station-hour. Shortage: any status reading in the hour shows no bikes available. Overflow: any status reading in the hour shows no free docks. (*from stakeholder*) An hour without readings has an unknown outcome, not a negative one. (*inferred*)
- Observation window: The 14 days before the forecast time. (*from stakeholder*)
- Outcome window: The 24 hours starting at midnight New York time. (*from stakeholder*) [TODO: handling of daylight-saving transition days]
- Availability cutoff: Only information available before midnight. (*from stakeholder*) A trip still in progress at midnight must not contribute its later end time or destination. (*inferred*)

## Source Requirements

- Required sources: Citi Bike public trip files; station status history from Kaggle `rosenthal/citi-bike-stations`. (*observed*: both on device)
- Required history and volume: [TODO: training, validation and test periods]. On device: 111,469,262 cleaned trips from June 2013 to December 2020, and five status files from 2016-09-18 to 2020-12-31. (*observed*)
- Required identifiers and relationships: Trips and status must join by station and time.
  - 2016 to 2019: trip station ID matches status `legacy_id` for about 99.97% of trips. (*observed*)
  - 2020: trip IDs use a different format; station names match 99.05% of trips. (*observed*) [TODO: 2020 matching rule]
  - Status times are UTC and trip times are New York local time; both must be converted to one time base. (*observed*)
- Acceptable formats and update frequency: On device: zipped CSV trips, cleaned to Parquet, and Parquet status files polled about every 2 minutes. Poll times before August 2019 are accurate only to the hour. (*observed*) Public trip files are published monthly, so this study uses past data and does not run live. (*inferred*)
- Minimum completeness and accuracy: [TODO: not decided]

## Governance Requirements

- Ownership and access approval: Trip data is published by Citi Bike. [TODO: review its licence terms] Status history was collected by Ethan Rosenthal and is licensed CC BY 4.0. (*from domain documentation*: Kaggle dataset page)
- Permitted purpose: Coursework only; no live operational use. (*from stakeholder*)
- Sensitive attributes: Trips from 2013 to 2019 include birth year and gender. Rider details are not used. (*from stakeholder*) The earlier exploration notebook `notebooks/citibike.ipynb` summarises age and gender; it predates this rule. (*observed*)
- Retention and minimization: Raw data stays out of Git, and sources are credited. (*from stakeholder*) Birth year and gender are left out of model data. (*inferred*) [TODO: retention period]

## Gaps and Alternatives

- Missing requirements:
  - No status history before 2016-09-18. (*observed*)
  - Hours with no status reading: 2017 27.6% (mainly June to September), 2018 4.65% (mainly January), below 0.2% in the other covered years. (*observed*)
  - No recorded capacity before August 2019. (*observed*)
- Acceptable proxies and their limitations: [TODO: no proxy approved]. A candidate for capacity is available bikes plus free docks, which can miss broken bikes or docks. Empty and full states do not measure how much need went unmet, and recorded states include operators' bike movements.
- Conditions that make the study infeasible: [TODO: not decided]. Without status readings, the outcome cannot be determined for that period. (*inferred*)
