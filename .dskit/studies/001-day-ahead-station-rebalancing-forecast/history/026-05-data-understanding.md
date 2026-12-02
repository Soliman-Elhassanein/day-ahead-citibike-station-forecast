<!-- History entry: 026; IBM step: 05; Created: 2026-12-02T21:21:38+00:00; Reason: Validate the Open Bus source clock and station-hour coverage -->

# 05 — Data Understanding: The Open Bus snapshots

EXP-007 read all 45 verified tab-separated files and found 33,027,795 readings. All map to a nonempty source station ID, a valid 12-hour clock and the declared file month. No parsed bike or dock counts were negative. The hourly data contain 877 distinct source IDs. These IDs identify archive records and do not establish cross-year physical identity. December 2015 contains two observed dates. The latest timestamped hour is November 23, 2018 at 06:00 local.

October 2016 overlap by equal historical ID yields 354,575 hourly pairs across 666 IDs. The UTC+4 interpretation minimizes mean absolute difference in bikes (0.692 vs 1.717 or 1.719 at UTC+3 and UTC+5). A separate DuckDB probe found the lowest error at UTC+5 in December 2016, January 2017 and January 2018, and at UTC+4 in July 2017 and July 2018. This supports interpreting the source clock as America/New_York. The October comparison finds 22,526 empty and 13,189 full disagreements between archives. Different sample times within the hour can contribute. The overlap test does not establish a validated historical station crosswalk or a source precedence rule.
