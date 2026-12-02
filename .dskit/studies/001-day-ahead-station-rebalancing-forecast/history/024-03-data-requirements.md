<!-- History entry: 024; IBM step: 03; Created: 2026-12-02T20:41:11+00:00; Reason: Record requirements for the authorized Open Bus early station archive -->

# 03 — Data Requirements: Early station snapshots

Collect the user-authorized Open Bus raw NYC bike-share tables published for March 2015 through November 2018 for coursework. Each record should carry station identity, coordinates, poll date and time, and available bikes and docks. Retain the original timestamp fields and total docks when supplied. The source requests attribution. Verify the monthly listings, response sizes, readable headers and file SHA-256 digests. These checks establish download integrity. Timestamp interpretation, station matching, operating state and coverage need a separate overlap audit before deriving labels. Store raw files outside Git.
