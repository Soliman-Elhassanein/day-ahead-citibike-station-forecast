# Citi Bike Station Availability Forecast

Course project exploring whether Citi Bike trip history and station status data
can support day-ahead forecasts of station shortages and overflows. The planned
forecast is made at midnight for each station and hour in the following 24
hours. A shortage is an hour with at least one reading showing zero available
bikes; an overflow is an hour with at least one reading showing zero free docks.

The project is still in data collection and exploration. Model choice,
evaluation periods, baselines, and success criteria have not been decided.
Forecasts are for coursework and are not intended for live operational use.

The owner has chosen **Apache Spark** for the large-data pipeline: ingestion, quality checks, joins, hourly aggregation, and feature preparation. PySpark is the planned Python interface. Spark setup and notebook migration are pending; the setup commands below still describe the existing exploration environment.

## Project contents

- `download_citibike.py` lists and downloads all listed NYC and `JC-` trip
  archives from Citi Bike's public S3 bucket. Downloads run four at a time by
  default and resume partial files.
- `download_station_status.py` downloads the station status archive used in the
  project.
- `notebooks/citibike.ipynb` cleans and explores trip records.
- `notebooks/station_status.ipynb` explores station status history.
- `.dskit/` records the study plan, decisions, evidence, and handoff.

## Setup

Use Python 3 and install the pinned packages:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Download the Citi Bike trip archives:

```bash
.venv/bin/python download_citibike.py --list
.venv/bin/python download_citibike.py
```

The downloader saves archives under `data/raw/`. Re-run it to resume an
interrupted download. The raw archives, derived data, virtual environment, and
local caches are excluded from Git; users must download the data separately.

Start Jupyter Lab with:

```bash
.venv/bin/jupyter lab
```

## Data sources

- Citi Bike trip data: <https://s3.amazonaws.com/tripdata/index.html>
- Station status archive: [Ethan Rosenthal / Kaggle](https://www.kaggle.com/datasets/rosenthal/citi-bike-stations), annual files 2016–2026. All eleven files are downloaded locally; the available 2026 file ends September 27 by footer statistics.
- Supplemental March 2024 station status: NYC Comptroller's
  [`citi-bike-gbfs` sample-data branch](https://github.com/NYCComptroller/citi-bike-gbfs/tree/sample-data)

Review each source's current terms and attribution requirements before reuse.

See [`DATA_DOWNLOAD_STATUS.md`](DATA_DOWNLOAD_STATUS.md) for the archive-by-archive
download inventory. It is a timestamped snapshot; refresh it after any future
authorized downloads. The downloader's `--only FILENAME ...` option limits a run
to explicitly named archives.

The [Spark processing decision](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/019-02-analytic-approach.md) records the intended pipeline and open runtime choices.

The study's [data requirements and API endpoints](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/015-03-data-requirements.md)
and [collection coverage and provenance](.dskit/studies/001-day-ahead-station-rebalancing-forecast/history/018-04-data-collection.md)
are documented in the DataScienceKit records.

The station downloader defaults to 2016–2020. The six later annual files (18.32 GB) are now complete locally. To reproduce that download:

```bash
.venv/bin/python download_station_status.py --from 2021 --to 2026
```

The six later files passed size, Parquet marker and metadata checks, and full-file SHA-256 fingerprints are recorded. Station-hour completeness still needs validation. [Max Halford's monthly archive](https://github.com/MaxHalford/bike-sharing-history/blob/main/ARCHIVES.md) also offers later 2026 data, with an October sample verified locally.
