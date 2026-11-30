<!-- History entry: 008; IBM step: 04; Created: 2026-11-30T10:11:53+00:00; Reason: Record the actual archive names, API endpoints, current local download state, observed coverage, separate Jersey City files, and verified post-2020 station-status sources after revising requirements. -->

# 04 — Data Collection: Day-ahead station rebalancing forecast

Status: Draft. Source and lineage details are documented below. The extended
trip download is incomplete, post-2020 station-status data are not collected,
and minimum coverage/sufficiency criteria remain open.

## Collection Inventory

| Source | Owner | Collection method and API | Coverage / selected files | State at latest status snapshot | Access and terms |
|---|---|---|---|---|---|
| NYC Citi Bike trip histories | Lyft Bikes and Scooters / Citi Bike | `download_citibike.py`; public S3 ListObjectsV2 at `https://s3.amazonaws.com/tripdata?list-type=2`, then object GET `https://s3.amazonaws.com/tripdata/{filename}` | 45 NYC archives spanning 2013-06 through 2026-10: 2013–2023 yearly and 2024-01 through 2026-10 monthly; 32.86 GB listed at snapshot | 19 complete, 4 partial, 22 not yet downloaded; exact per-file state in `DATA_DOWNLOAD_STATUS.md` | [Citi Bike Data Sharing Policy](https://citibikenyc.com/data-sharing-policy): use for analysis and non-commercial studies/reports permitted; standalone redistribution prohibited |
| Jersey City trip histories | Lyft Bikes and Scooters / Citi Bike | Same public S3 listing and object GET API | Five specifically selected `JC-` archives, 2015-09 to 2016-01; separate from NYC data | All five complete and size-verified | Same Citi Bike Data Sharing Policy. Supplementary only; current approved study population is NYC |
| Historical station status | Ethan Rosenthal (third-party collector) | `download_station_status.py`; Kaggle dataset listing `https://www.kaggle.com/api/v1/datasets/list/rosenthal/citi-bike-stations`; file download `https://www.kaggle.com/api/v1/datasets/download/rosenthal/citi-bike-stations/{filename}` | Five yearly Parquet files, 2016-09-18 through 2020-12-31; 3.24 GB | All five present; fingerprints in `artifacts/manifest.md` | Kaggle dataset documents CC BY 4.0; attribute Ethan Rosenthal and the dataset |
| Live station metadata/status | Citi Bike | GBFS 2.3 discovery `https://gbfs.citibikenyc.com/gbfs/2.3/gbfs.json`; discovered feeds include `https://gbfs.lyft.com/gbfs/2.3/bkn/en/station_information.json` and `https://gbfs.lyft.com/gbfs/2.3/bkn/en/station_status.json` | Current station information and status only | Queried during initial exploration; not an archived time series and not registered as historical data | Public current feed; use its documented interface |
| Later historical station status (possible supplement) | NYC Comptroller / NYCComptroller GitHub project | [Comptroller report](https://comptroller.nyc.gov/reports/riding-forward-overhauling-citi-bikes-contract-for-better-more-equitable-service/) and [GBFS collection repository](https://github.com/NYCComptroller/citi-bike-gbfs) | Report describes 15-minute captures in June–July 2023; repository says its `sample-data` branch contains some March 2024 snapshots | Not collected into this study; neither source supplies a continuous 2021-onward archive | Access/terms for any copies must be reviewed before collection or reuse |

The trip archive status above refers to snapshot `DATA_DOWNLOAD_STATUS.md` (created
2026-11-30 11:49 Africa/Cairo). It listed 24 of 50 archives complete, 4 partial,
and 22 absent, including the five complete Jersey City archives. The expected
NYC-only counts are therefore 19 complete, 4 partial, and 22 absent. The
snapshot must be refreshed after resuming or completing the download.

## APIs and File Naming

- Official source landing page: [Citi Bike System Data](https://citibikenyc.com/system-data).
- Citi Bike's trip objects are downloaded as ZIP files containing CSVs. NYC
  archive keys have no `JC-` prefix; Jersey City keys begin with `JC-`. For
  example: `2020-citibike-tripdata.zip` is NYC data, while
  `JC-202001-citibike-tripdata.csv.zip` is a separate Jersey City archive.
  The [NYC dataset catalog](https://catalog.data.gov/dataset/citi-bike-system-data)
  confirms that `JC`-prefixed files are Jersey City data.
- `download_citibike.py` queries all S3 listing pages and currently selects NYC
  archives matching yearly/monthly filename patterns plus exactly the five
  user-requested Jersey City keys. It uses four concurrent downloads by
  default, resumes `.part` files, and checks final byte size against the S3
  listing before renaming a file as complete.
- The Kaggle downloader lists the dataset files through the Kaggle API and
  downloads the five annual Parquet files. It checks expected file size and
  Parquet start/end markers. No API key was needed for these public requests.
- GBFS discovery is a metadata endpoint that publishes the current feed URLs.
  `station_information` gives current station descriptions/locations/capacity;
  `station_status` gives current inventory. Repeated polling is necessary to
  create a historical time series. The project did not configure a poller.

## Lineage, Sampling, and Joins

- Citi Bike trip files are operator-published ride records, with multiple CSVs
  inside some monthly archives. Citi Bike reports that it removes staff/test
  rides and trips under 60 seconds; high-volume monthly archives may contain
  several CSVs whose rows must be combined.
- The five Jersey City archives were selected because the owner supplied those
  five links. They are not a representative or complete Jersey City history and
  are kept separate from the NYC station analysis.
- Historical station status is a third-party reconstruction from Citi Bike's
  public feed, polled about every two minutes. Before August 2019, report times
  have only hourly precision. The Kaggle collector's archive has gaps; notably,
  mid-2017 and January 2018 have substantial system-wide missing periods.
- No row sampling was applied by this project. The expanded 2021–2026 and
  Jersey City trip zips have not yet been cleaned or counted into trip rows.
- Historical trip/status joins require date-appropriate station identity.
  Existing checks found high trip-to-status matches for 2016–2019 and a
  different ID format in 2020. [TODO: finalize the 2020 mapping rule.]
- Trip datetimes are New York local time; status timestamps are UTC. They must
  be converted to a common time basis with daylight-saving transitions handled.
- Only information available by the midnight forecast cutoff may be used. A
  trip's later arrival time/destination cannot be treated as known when that
  trip is still in progress at forecast time.

## Collection Checks and Coverage

- The original eight NYC archives for 2013–2020 are fingerprinted as ART-006
  through ART-013 and had previously passed `unzip -t`. The five station
  Parquet files are ART-001 through ART-005; their sizes and SHA-256 values are
  recorded in `artifacts/manifest.md`.
- The 2021–2026 and five Jersey City archive states, expected byte sizes, and
  local byte sizes are listed individually in `DATA_DOWNLOAD_STATUS.md`.
  A matching byte count is checked by the downloader; expanded archives have
  not all received an independent `unzip -t` check or content fingerprint.
- Cleaned-trip row counts and year-by-year quality checks currently cover only
  the original 2013–2020 data in `notebooks/citibike.ipynb`. No such checks
  have been run on the later trip archives.
- Station status provides the two observed target fields from 2016-09-18 to
  2020-12-31. System-wide missing status hours were 3 in 2016, 2,421 (27.6%)
  in 2017, 407 (4.65%) in 2018, 1 in 2019, and 5 in 2020. [TODO: check
  per-station coverage.] Capacity is absent before August 2019 and partly
  missing later. [TODO: decide capacity handling.]
- The 2023 Comptroller capture and March 2024 GitHub sample are known leads, not
  collected/approved study inputs. They cannot bridge the entire post-2020
  target-label gap.
- Raw and derived data remain under `data/`, which `.gitignore` excludes from
  Git. The status inventory is committed; the data files themselves are not.

## Sufficiency and Next Action

- The existing 2016–2020 status archive overlaps with trip history and can
  support further exploration, subject to station-hour coverage checks and
  unresolved quality rules.
- The new trip files provide post-2020 rides, but no matching continuous
  post-2020 station-status labels have been collected. They are insufficient by
  themselves for supervised post-2020 empty/full evaluation.
- The available status history is not yet judged sufficient: [TODO: set minimum
  coverage and final study periods; decide station rules, capacity handling,
  and the 2020 identity rule.]
- Next: refresh `DATA_DOWNLOAD_STATUS.md`, resume the unfinished S3 downloads,
  check the per-station/hour status coverage, and decide whether a post-2020
  status source can be obtained before selecting evaluation periods.
