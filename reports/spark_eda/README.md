# Expanded-data Spark exploration

Full-data exploratory run for EXP-001. All table calculations run in Spark; the notebooks plot only bounded aggregates. No model, time split, data-quality threshold or final station population was selected.

- Annual station files: 11; 3,900,245,113 raw records.
- Combined observed raw-station/UTC-hour keys: 129,925,403.
- Trip archives: 178; 340,909,461 observed CSV rows after excluding documented alternate packaging variants.

Station summaries are feed-wide and can include New Jersey. Trip geography is kept separate. Raw historical station IDs are not assumed to identify the same physical station across every era. The 2026 annual station file ends September 27; the October supplement is a different source.

## Main findings

- Later station history is present, but coverage is not uninterrupted. The gap table below measures missing system hours rather than inferring completeness from downloaded file counts.
- Capacity and operating flags are absent from 2016 through 2018. Observation cadence and raw station IDs also change across eras; annual outcome rates are not directly comparable without accounting for these changes.
- Downloaded JC archives contain no July 2022 trip observations. The NYC monthly sequence has no missing month between its observed endpoints.
- A historical station crosswalk is needed before joining trip features to status labels. Matching a name alone is not proof of physical identity.

## Observed station outcomes

Rates are fractions of observed hours with a valid reading of that outcome. The operational view additionally requires installed/renting/returning flags to be true at a qualifying reading. Unknown flags do not become negatives. No row exclusion rule was adopted.

| UTC year | Raw station IDs | Observed station-hours | Shortage | Overflow | Operational shortage | Operational overflow |
|---|---:|---:|---:|---:|---:|---:|
| 2016 | 676 | 1,657,862 | 17.63% | 10.31% | unknown | unknown |
| 2017 | 869 | 4,606,150 | 21.30% | 9.76% | unknown | unknown |
| 2018 | 882 | 6,802,173 | 19.08% | 7.00% | unknown | unknown |
| 2019 | 1,010 | 7,445,951 | 15.96% | 10.49% | 14.88% | 9.89% |
| 2020 | 2,274 | 9,184,994 | 13.60% | 8.73% | 11.43% | 7.50% |
| 2021 | 1,664 | 13,120,348 | 12.29% | 10.19% | 9.75% | 8.31% |
| 2022 | 1,876 | 14,796,754 | 13.58% | 12.03% | 10.93% | 9.39% |
| 2023 | 4,162 | 17,431,401 | 11.87% | 11.19% | 9.57% | 8.97% |
| 2024 | 2,299 | 19,471,057 | 6.93% | 11.35% | 5.46% | 10.32% |
| 2025 | 2,354 | 19,772,421 | 8.59% | 11.89% | 6.50% | 10.30% |
| 2026 | 2,563 | 15,636,292 | 10.94% | 15.03% | 7.43% | 12.15% |

## Coverage and measurement limits

System-wide missing UTC hours between each year's observation endpoints:

| UTC year | Missing system hours |
|---|---:|
| 2016 | 3 |
| 2017 | 2,421 |
| 2018 | 407 |
| 2019 | 1 |
| 2020 | 5 |
| 2021 | 4 |
| 2022 | 0 |
| 2023 | 23 |
| 2024 | 0 |
| 2025 | 4 |
| 2026 | 0 |

Hours represented in multiple annual files: 0; these are merged into one observed hour, retaining source row counts. This is not raw-row deduplication.

Fourteen-day history coverage uses all local calendar days between a raw station ID's observed endpoints, including zero-observation days. Expected hours account for DST. The first fourteen lifetime days are excluded. The 90% threshold is descriptive, not a chosen inclusion rule.

| Year | Eligible calendar station-days | At least 90% prior hours | All prior hours |
|---|---:|---:|---:|
| 2016 | 60,780 | 99.22% | 71.99% |
| 2017 | 262,036 | 69.48% | 54.17% |
| 2018 | 307,608 | 89.16% | 80.65% |
| 2019 | 322,578 | 95.43% | 91.64% |
| 2020 | 391,542 | 96.66% | 92.25% |
| 2021 | 549,186 | 98.57% | 94.42% |
| 2022 | 618,529 | 99.09% | 99.02% |
| 2023 | 700,770 | 99.50% | 91.15% |
| 2024 | 816,265 | 99.18% | 99.02% |
| 2025 | 827,839 | 99.37% | 95.45% |
| 2026 | 650,918 | 99.60% | 99.55% |

2025 NYC trip-start matching by raw_id: 0.00% uniquely matched, 0.00% ambiguous. These are source-year diagnostics, not accepted model joins.

2025 NYC trip-start matching by legacy_id: 0.00% uniquely matched, 0.00% ambiguous. These are source-year diagnostics, not accepted model joins.

2025 NYC trip-start matching by name: 99.39% uniquely matched, 0.54% ambiguous. These are source-year diagnostics, not accepted model joins.

## Trip source rows

These are observed source rows, not guaranteed unique rides. Modern repeated ride IDs are measured separately. Legacy exact-row duplicates have not been exhaustively audited. No old one-minute/24-hour cleaning rule is silently reused. NYC 2013, JC 2015 and 2026 are partial years; use actual monthly tables before comparing growth.

| Geography | Source year | Rows | Invalid start times | Missing start IDs | Under 1 minute | Over 1 day |
|---|---|---:|---:|---:|---:|---:|
| JC | 2015 | 52,883 | 0 | 0 | 0 | 36 |
| JC | 2016 | 247,584 | 0 | 0 | 0 | 93 |
| JC | 2017 | 294,928 | 0 | 0 | 0 | 119 |
| JC | 2018 | 353,892 | 0 | 0 | 0 | 135 |
| JC | 2019 | 404,947 | 0 | 0 | 0 | 150 |
| JC | 2020 | 336,802 | 0 | 0 | 0 | 304 |
| JC | 2021 | 644,443 | 0 | 0 | 13,609 | 1,115 |
| JC | 2022 | 786,983 | 0 | 10 | 16,114 | 1,750 |
| JC | 2023 | 988,851 | 0 | 85 | 22,586 | 982 |
| JC | 2024 | 1,052,451 | 0 | 104 | 7,205 | 382 |
| JC | 2025 | 1,002,704 | 0 | 3 | 7 | 364 |
| JC | 2026 | 854,135 | 0 | 3 | 0 | 493 |
| NYC | 2013 | 5,614,888 | 0 | 0 | 0 | 634 |
| NYC | 2014 | 8,081,216 | 0 | 0 | 0 | 553 |
| NYC | 2015 | 9,937,969 | 0 | 0 | 0 | 2,591 |
| NYC | 2016 | 13,845,655 | 0 | 0 | 0 | 3,577 |
| NYC | 2017 | 16,364,657 | 0 | 0 | 0 | 4,169 |
| NYC | 2018 | 17,548,339 | 0 | 2,497 | 0 | 4,524 |
| NYC | 2019 | 20,551,697 | 0 | 180 | 0 | 6,118 |
| NYC | 2020 | 19,562,314 | 0 | 111 | 85 | 15,221 |
| NYC | 2021 | 27,130,122 | 0 | 493 | 566 | 25,198 |
| NYC | 2022 | 29,838,806 | 0 | 49 | 371 | 39,994 |
| NYC | 2023 | 35,106,986 | 0 | 18,198 | 395 | 26,640 |
| NYC | 2024 | 44,303,209 | 0 | 29,835 | 430 | 10,936 |
| NYC | 2025 | 45,771,102 | 0 | 20,271 | 489 | 9,066 |
| NYC | 2026 | 40,231,898 | 0 | 23,322 | 3 | 9,242 |

NYC: 161 observed months; absent months between the observed endpoints: [].

JC: 133 observed months; absent months between the observed endpoints: ['2022-07'].

## Identity, timing and leakage

- ID, legacy-ID and name matches are separate diagnostics. Ambiguous names/IDs are not accepted as final joins; current_station_id is a hindsight field.
- Before August 2019, legacy-hourly poll times do not establish order within an hour. Repeated precise poll keys are measured separately from rounded timestamps.
- Stale reports can describe idle or offline stations; neither is assumed from age alone. Capacity and operational flags are missing in older periods; source-level nulls are recorded.
- Trip strings are New York wall time; inferred durations beginning on DST-change days are flagged. Future arrivals/destinations are not available at midnight.
- Data from the forecast day, future metadata and transformations fitted using future periods must not enter features. This run fits no transformations or models.
- Persistence rates use exact UTC lags, with observed-pair denominators; they are descriptive associations, not validation scores. Source-year boundary pairs are incomplete.
- Supplemental Parquet sources remain separate because their timing, station IDs and reuse terms differ. Source counts do not resolve missingness or licence questions.

## Reproduction and evidence

Run the commands in the repository README. input_manifest.json records every selected archive/CSV member, sizes and ZIP CRCs, plus annual station input identities. Existing cryptographic raw-file fingerprints are in the study artifact manifest; the expanded trip ZIPs are not all separately SHA-256 fingerprinted. runtime.json records Spark/Python/Java and resource settings. fingerprints.json pins the aggregate JSON tables. Quantiles use Spark percentile_approx and are approximate.
prepared_station_manifest.json records SHA-256 hashes for the local canonical hourly and coverage Parquet snapshot. Spark raw station counts are also checked against independent Parquet footer row counts.

The updated notebooks are notebooks/citibike.ipynb and notebooks/station_status.ipynb. Earlier DuckDB notebook versions remain in Git history before this change. No sealed evaluation partition exists yet; select evaluation periods and metrics before modeling, without using future model-performance results.
