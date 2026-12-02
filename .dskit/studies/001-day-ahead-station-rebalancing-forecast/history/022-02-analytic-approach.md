<!-- History entry: 022; IBM step: 02; Created: 2026-12-02T14:48:34+00:00; Reason: Owner specified station-ID-free hourly departure and arrival count forecasts, holiday and break distances, and four-week same-slot trip statistics. -->

# 02 — Analytic Approach: Hourly trip count forecasts

This specification supersedes the model inputs and outputs in entry 019. The study still issues forecasts at New York midnight for the following 24 hours and uses Spark for preparation.

## Owner decisions

- Training grain: one station and target hour per midnight forecast. Station ID is a row key for construction, joins, and reporting. It is excluded from the model inputs, including encoded station IDs.
- Model outputs: predicted departures and predicted arrivals in the target hour. Train against actual trip starts and ends, each assigned to its own station and event time.
- Inputs: target hour, day of week, weekend flag, month, holiday flag, calendar distances to upcoming holidays and recent vacations, and mean and variance of weekday-matched trip counts over the past four weeks.
- Store observed empty and full flags as evaluation fields. A valid zero-bike or zero-free-dock reading during the target hour sets its flag. Leave the flag unknown if there are no qualifying readings. The model returns trip counts only.
- The proposed 20%–80% inventory band belongs to the separately evaluated rebalancing policy.

## Proposed feature definitions

- Measure history for the same station, local weekday and target hour at one, two, three and four weeks earlier. Compute means and sample variances separately for departures and arrivals. The target-hour interpretation and sample variance are implementation proposals. Only use counts known by the forecast cutoff. Preserve missing weeks as missing data. Flag incomplete windows in data quality checks. Sample variance requires at least two observed weeks.
- Measure calendar features in New York local calendar days. The holiday flag applies to the target date. Use days until the next holiday and days since the previous holiday as separate inputs. A holiday on the target date has distance zero.
- For vacation periods, measure days since the last period ended and days until the next begins. Propose duration bands of one day, two to three days, and four or more days. Build both directions for each class once the eligible breaks and calendar are chosen. An active period in the relevant class has distance zero. A missing calendar boundary yields an unknown distance. Federal holidays and school breaks are separate calendar concepts and may overlap.
- Distinguish completed trip times from the date the source released those records. The public monthly files may be too delayed to reproduce all four weekly observations at an actual midnight cutoff. Check the intended data availability, and label any retrospective-only experiment explicitly.

## Evidence and next action

Proposed baseline: use the same four-week historical mean for each count. Measure count errors for departures and arrivals separately and break them out by observed empty/full status. Choose metrics, time splits, and success thresholds before modeling. The first preparation work is to establish the holiday and vacation calendars and verify a dated station mapping and as-of data access, then build a small Spark sample and reconcile its counts.
