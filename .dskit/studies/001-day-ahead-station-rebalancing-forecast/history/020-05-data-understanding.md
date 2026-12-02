<!-- History entry: 020; IBM step: 05; Created: 2026-12-01T14:44:13+00:00; Reason: Owner requested a fresh exploration of all downloaded trip and station data using Spark; build reproducible full-data diagnostics and updated notebooks. -->

# 05 — Data Understanding: Expanded-data Spark exploration

Status: EXP-001 completed. Full scans, diagnostics, reconciliation, aggregate packaging and clean-kernel notebook execution passed. Prepared snapshot and report artifacts: ART-030–ART-033.

## Question and scope

Assess whether downloaded station history supports the approved midnight forecast of shortage/overflow for each of the next 24 hours using the previous 14 days. This is descriptive exploration, not a model result or an approval of training periods, station selection or quality thresholds. The Spark processing requirement is owner-approved in entry 019.

- Trips: every selected CSV part from all 178 source archives, NYC and JC kept separate, 2013–October 2026. The full Spark trip scan measured 340,909,461 source rows: NYC 333,888,858 and JC 7,020,603. These are not guaranteed unique rides.
- Station status: all eleven annual Kaggle Parquets, 2016–2026. Independent source-footer metadata totals 3,900,245,113 raw records; the full Spark scan reconciles to this total. The 2026 file ends September 27.
- Supplemental station sources: already-local Comptroller March 2024, recovered MacWright June–July 2023, and three Max Halford monthly sample files. Their timestamps, IDs and terms differ; source checks remain separate from the annual panel.
- Station diagnostics describe the entire source feed and can include NJ. The approved model population remains NYC; historical station IDs and geographic selection rules are not finalized.

## Structure and source changes

All yearly station files have typed Parquet schemas with counts, flags, capacity, source and poll/report/metadata timestamps. Trip headers vary by era and by archive member; nested ZIPs and split parts are read through explicit string schemas and normalized to typed event columns in Spark. Source fields are inventoried rather than guessed from a single sample. Rider demographics are excluded from the analytical schema.

Monthly repackaged CSV alternatives must not be counted as additional rides. The extraction manifest records which month-folder split parts were selected and which flat monthly alternatives were excluded. Row-level duplicate rules remain distinct from packaging selection.

## Trip observations already measured

The completed trip scan found no unparseable start timestamps or malformed CSV records in selected data. Missing station IDs and extreme durations remain visible in the quality tables rather than being silently removed. Modern repeated ride IDs are measured separately; exact legacy duplicate rows have not been exhaustively audited.

NYC has observations in all 161 months between June 2013 and October 2026. JC has 133 observed months between September 2015 and October 2026, with July 2022 absent. Source-archive completion therefore does not establish an uninterrupted JC history. NYC 2013, JC 2015 and 2026 are partial years.

Trip strings are local wall time, retained as TIMESTAMP_NTZ. Durations use recorded tripduration where present, otherwise wall-clock differences; trips beginning on DST transition dates are flagged. This is not a complete resolution of all ambiguous or DST-crossing trips.

## Station measurement and outcome checks

- Raw source/region breakdowns measure null fields, missing/invalid capacity, negative bike/dock counts, both-zero readings, operability, temporary IDs, old reports and future metadata/report times. Missing flags are not interpreted as operational.
- The older 2016–2018 files have no capacity; 2019 capacity is partly missing. Later capacity missingness and source changes are quantified by year, not silently forward-filled from today's feed.
- Source timestamps before August 2019 include legacy hourly rounding. Repeated precise poll keys are counted separately; coarse timestamps cannot determine the order of readings within an hour.
- An observed hourly outcome is any valid zero bike/dock count. No valid reading gives null/unknown, not a negative. Operationally-qualified rates require flags true at a qualifying reading; this is a separate view, not an approved filtering rule.
- UTC hour keys preserve repeated New York clock-change hours. Combined annual hourly tables explicitly merge duplicate station/hour keys and report any source overlaps, retaining source-row totals. Raw row/poll deduplication is not implied.
- Spark-to-Python timestamp displays initially inherited the Cairo host timezone. Report instants now use explicit UTC serialization; source timestamp aggregates are refreshed in Spark before publication. Physical source instants and UTC arithmetic remain unchanged.

## Coverage, relationships and bias

System gaps are counted between annual first/last observed UTC hours, without labeling dates outside collection endpoints as missing. Per-station coverage is measured between raw-ID endpoints and includes system gaps. A single observed station does not establish network-wide completeness.

The previous-14-day diagnostic expands local calendars to include no-observation days, accounts for 23/25-hour DST days and excludes initial days without an observable full history window. The 90% completeness threshold is descriptive, not adopted for model inclusion. Retrospectively inferred entity lifetimes must not become future-presence features.

Monthly outcomes, local hour/weekday profiles, station coverage distributions and exact 1/24-hour persistence are descriptive relationships. Observation cadence, network expansion, unresolved station continuity and geographic mixtures can change rates. No persistence result is presented as an evaluated forecasting baseline.

Raw IDs, legacy IDs and names are compared as separate weighted trip-start matching diagnostics. Ambiguous mappings are flagged, not accepted as final joins. Historical relocation/renaming and different ID formats require a dated crosswalk. The current_station_id field is a hindsight mapping and is not a predictive feature.

## Leakage and sufficiency

Only observations and metadata available before midnight may become inputs. Future trip arrivals/destinations, same-day target observations, later station metadata and future-derived mappings are excluded from the feature design. This run does not fit scaling, imputation, feature selection, models or evaluation splits. The candidate-field audit does not pass the unperformed full feature-pipeline leakage gate.

The expanded source resolves the earlier mistaken claim that post-2020 status files were unavailable. Availability and size/metadata checks do not establish label sufficiency: station-hour completeness, geography, identity, capacity/operability handling and time splits still require decisions.

## Evidence and reproduction

Reusable code: src/citibike_spark/. Updated notebooks: notebooks/citibike.ipynb and notebooks/station_status.ipynb. Full bounded evidence is packaged under reports/spark_eda with runtime, source manifests and fingerprints. EXP-001 records execution, initial bottlenecks and corrections. Stage 06 documents every exploration derivation. Earlier notebooks remain in Git history.

## Measured full-scope coverage and integration findings

The canonical table contains 129,925,403 observed raw-station/UTC-hour keys. No station/hour key appears in multiple annual files in this run. Annual source row totals are retained; this does not assert exact raw-row uniqueness.

Missing system hours between each year's observed endpoints: 2016: 3; 2017: 2,421; 2018: 407; 2019: 1; 2020: 5; 2021: 4; 2022: 0; 2023: 23; 2024: 0; 2025: 4; 2026: 0. Endpoint-limited 2016 and 2026 are partial years. These counts do not prove that every station was represented in the remaining hours.

In 2025, 827,839 calendar station-days meet the initial-lifetime eligibility rule. Of these, 99.3667% have at least 90% of expected hourly observations in their prior 14 local days; 95.4510% have all expected hours. This is a descriptive coverage result, not a model inclusion threshold or a guarantee of valid operating labels.

For 2025 NYC trip starts, raw-ID and legacy-ID equality each uniquely match zero of 45,771,102 source trip rows. Name equality uniquely matches 45,494,015, while 245,882 map to multiple raw status IDs. A checked dated crosswalk is therefore required before trip-derived features can be joined to labels. A same-name match alone is insufficient evidence of physical continuity.

The 2025 feed-wide observed-hour shortage rate is 8.5914% and overflow rate 11.8890%; these are any-valid-reading labels, not finalized NYC-only operational rates or causal comparisons with other years. Full yearly raw and operational rates and denominators remain in the aggregate tables.

## Follow-up on operator activity

EXP-002 used Spark to subtract recorded trip flows from inventory changes in a July 2025 week. The strict screen found 70 candidate additions and six removals, including three apparent refills from empty. The public operator report gives monthly totals. Attribution needs station action logs. See notebooks/rebalancing.ipynb and ART-034.

EXP-003 extends the pilot across the downloaded years. It found 55,020 strict station-interval candidates in eligible 2019–2026 data and 60,082 separate legacy bike-trajectory gaps of 2–15 minutes. Older status timestamps and fields limit strict coverage. See ART-035 to ART-039 and the executed rebalancing notebook.
