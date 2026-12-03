<!-- History entry: 032; IBM step: 06; Created: 2026-12-03T10:51:47+00:00; Reason: Export only station-hours with both observed trip targets -->

# 06 — Data Preparation: Training export with known trip counts

Version 005 exports station-hour rows where both actual trip targets are known. It excludes 1,812,156 rows with unknown counts and retains 63,787,869 rows across the original splits. Actual zeros and missing input features remain in the data. The source date assignments and station-hour grain are preserved. The test data was checked for export integrity and remains unused for model evaluation.

EXP-011 records the export command and the independent comparison with version 004.
