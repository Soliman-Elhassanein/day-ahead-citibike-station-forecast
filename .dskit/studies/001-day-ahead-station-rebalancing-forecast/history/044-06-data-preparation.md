<!-- History entry: 044; IBM step: 06; Created: 2026-12-10T08:23:36+00:00; Reason: Benchmark Spark scalability, parallelism and shuffle-partition behavior on v006 train samples; validates the big-data runtime and tunes pipeline settings (owner-requested, extends W-011) -->

# 06 — Data Preparation: Spark runtime benchmarks on v006 train subsets

Status: Completed. Owner-requested runtime evidence for the big-data Spark standard (W-010, W-011). No data, feature, model or success rule changed; the validation and test splits were not read; no new dataset version was produced.

## What was benchmarked and why

The registry through EXP-042 is dominated by modeling and evaluation experiments. The owner asked for experiments about the big-data side of the project: how the pipeline's Spark runtime behaves as data and resources change, and how its shuffle settings perform. Two experiments (EXP-043, EXP-044) run pipeline-shaped jobs on bounded subsets of the existing v006 train split:

- `scan`: read the selected Parquet shards and sum the two target columns (a real column read; a bare `count()` answers from Parquet footers alone).
- `aggregate`: groupBy station and hour with six aggregates, then count groups (the station-history aggregation shape; a full shuffle).
- `shuffle_write`: xxhash64-ordered repartition, `sortWithinPartitions`, Parquet write (the exact v006 export step).

Inputs are the first k of the 64 hash-shuffled v006 train shards (k = 1, 4, 16, 64 → 698,097 to 44,618,527 rows). Because the v006 writer hashed every row before writing, each subset is a uniform row mix; no sampling randomness is introduced. Each configuration runs one unmeasured warmup and three measured runs; wall time comes from `perf_counter`, and stage evidence (task counts, shuffle bytes, spill, per-task run-time spread) is parsed from the session's uncompressed event log under the Spark cache directory, outside the repository. Runs are CPU-only; the shared GPU is not touched.

## EXP-043 — scalability with rows and threads (reports/spark_bench/scaling.json, ART-079)

Data arm at 24 threads (medians of three runs):

| Input | Rows | scan | aggregate | shuffle_write |
|---|---:|---:|---:|---:|
| k=1 | 698,097 | 0.139 s | 0.265 s | 0.864 s |
| k=4 | 2,789,184 | 0.095 s | 0.312 s | 1.234 s |
| k=16 | 11,155,170 | 0.100 s | 0.750 s | 5.003 s |
| k=64 (full split) | 44,618,527 | 0.159 s | 1.093 s | 16.697 s |

The export write — the pipeline's dominant data-preparation cost — scales near-linearly (log-log slope 0.74; 4.56 GB full-column shuffle, 901 MB written). The aggregation absorbs row growth through partial aggregation (slope 0.37; its shuffle is bound by group cardinality, 70.4 MB at 44.6M rows). Warm-cache, column-pruned scans are overhead-bound (slope 0.03). Thread arm on k=16: speedup over `local[4]` reaches 1.77× (aggregate) and 1.2–1.4× (write) at 8–16 threads and plateaus by 16; parallel efficiency at 16+ threads is 0.2–0.4. The full-split scan counted exactly the manifest's 44,618,527 rows. No run spilled.

## EXP-044 — shuffle and partition behavior (reports/spark_bench/shuffle_partitioning.json, ART-080)

On k=16 (11,155,170 rows): the `spark.sql.shuffle.partitions` sweep (AQE off) is flat from 12 to 96 partitions (0.329–0.334 s); 4 partitions are straggler-bound (0.397 s), 384 cost +27% through per-task overhead, and no point spills. AQE at the default 192 coalesces to 25 post-shuffle tasks and is slightly faster than AQE off. The export shard sweep is the sensitive one: the dominant stage is the repartition shuffle write (1.14 GB), taking p50 3.0 s at n=64 (pipeline default), 5.3 s at n=128, and 0.9 s at n=256 — the n=256 point crosses Spark's `bypassMergeSort` threshold (200) and switches to the serialized sort-based shuffle writer. This reproduced across two full runs. The option of changing the export layout is parked as TH-20261210-bf20ce; no setting was changed.

## Checks, reproduction and limitations

- Boundary check in code: the k=64 scan must equal the v006 manifest row count (passed).
- Zero memory or disk spill in every measured run; post-shuffle task counts equal the configured partition counts; AQE coalescing visible in the event log.
- Both experiments ran twice end to end on 2026-12-10 (an earlier harness draft had stage-window bleed, footer-only scans and a slope bug; those reports were discarded). Wall times agree within ~5%.
- Ruff check and format pass on the new module and tests; `tests/test_spark_bench.py` (8 checks) passes; the full suite (51 tests) passes. `runtime.session` gained a `configs` parameter used to enable event logging; existing callers are unchanged.
- Limitations: one machine (24 threads, 62 GiB, shared data mount), warm page cache, three repetitions; the thread arm is measured at k=16 only. The bypass-writer interpretation of the n=128/256 gap is inference from stage timings, not direct measurement.

## Consequences for the study

The big-data decision is supported by measurement: the pipeline's heavy stage scales near-linearly with rows, and Spark's distributed machinery (partial aggregation, AQE coalescing, shuffle writers) — not single-node I/O — dominates where it should. The pipeline defaults (24 threads, AQE on, 192 shuffle partitions, 64 export shards) are confirmed reasonable; no runtime setting needs changing now. The benchmark harness (`python -m citibike_spark.spark_bench scaling|partitions`) is reusable for future runtime questions. The modeling next action (W-026, Track A stabilization and test pre-registration) is unchanged.
