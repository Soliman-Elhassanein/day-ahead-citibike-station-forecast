<!-- History entry: 025; IBM step: 04; Created: 2026-12-02T20:41:21+00:00; Reason: Download and verify published Open Bus station snapshot files -->

# 04 — Data Collection: The Open Bus station snapshots

The user authorized the NYC bike-share raw station tables published by [The Open Bus](https://www.theopenbus.com/raw-data.html). The source asks users to credit it. The download covers the two published Drive folders labeled March 2015–May 2016 and June 2016–November 2018. Collect the raw station table in each monthly directory. Each acts as a source for actual observations, including bike and dock counts, station identifiers and coordinates, and local date and clock fields. The derived empty/full summary tables are outside this raw-source collection.

The expected inventory is 45 files and 2,738,319,636 bytes. Read file lengths through HTTP range responses, resume interrupted transfers, and require the downloaded byte count to agree with the source. Verify the header and a sample row, then calculate SHA-256. Preserve source columns and delimiters, including extra columns present in some months.

The December 2015 file contains rows dated December 30 and 31 only. The remaining files still need a station-hour completeness and timestamp audit. The first integration check should compare October 2016 with the existing annual station archive, including station IDs, geographic matches, time convention, and agreement on observed empty/full readings.

All 45 listed files were downloaded and verified against the independent source-size inventory. A second pass checked local sizes and hashes. No partial transfers remain. The tracked manifest is `reports/open_bus_station_archive.json`. The original files and detailed local manifest are under `data/external/the_open_bus/bikeshare_nyc/`.
