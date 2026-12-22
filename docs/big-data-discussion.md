# The Big-Data Side — Discussion Guide

How to present this project as a **big-data / Apache Spark** project: what it is, where the code lives, which evidence to show, and the questions you should expect.

---

## 1. One-paragraph framing

This is a single-machine **big-data project**: every full-scale stage — ingestion, cleaning, aggregation, feature building, training and scoring — runs on **Apache Spark (PySpark 4.3.0, local[24])**, with model training on one NVIDIA RTX 5070 Ti through Spark-integrated launchers (`TorchDistributor`, `xgboost.spark` with `device=cuda`). The data is far too large for pandas: the pipeline processes **3.9 billion station records**, **340.9 million trip rows**, and builds a **63.8 million-row** training table. The study follows the IBM Data Science Methodology and every run is recorded under `.dskit/` (44 experiments, 80 fingerprinted artifacts).

## 2. The data at a glance

| Item | Scale |
|---|---|
| Citi Bike trip archives (2013–2026, NYC + JC) | 178 ZIPs, size-checked, resumable downloader |
| Kaggle station-status files (2016–2026) | 11 annual files; the 2021–2026 set alone is **18.32 GB** |
| The Open Bus station snapshots (2015–2018) | 45 files, 2.74 GB, downloaded by hand |
| Raw station records ever scanned in Spark | **3,900,245,113** (EXP-001, reconciled to source footers) |
| Trip rows normalized in Spark | **340.9 million** |
| Observed station-hours | **129.9 million** |
| Training table v006 (current) | 44.6M train + 9.49M validation + 9.67M test rows, 1.2 GB Parquet |

Everything raw stays out of Git; every dataset and report is fingerprinted (SHA-256) in the artifact manifest.

## 3. Where the code lives

```text
download_citibike.py            # trip archive downloader (resumable, 4 parallel)
download_station_status.py      # Kaggle station-status downloader
src/citibike_spark/
├── runtime.py                 # THE shared Spark session factory (local[N], memory, shuffle dir, event logs)
├── eda.py / stations.py / trips.py / summaries.py / diagnostics.py / presentation.py
│                              # Spark exploration: schemas, normalization, coverage + quality audits
├── rebalancing*.py / verify_rebalancing.py   # truck-rebalancing screens across all years (Spark)
├── training_data.py           # hourly departures/arrivals dataset + 4-week history features (v001)
├── random_split.py            # whole-date random split (v002)
├── training_export.py         # export steps (v004/v005)
├── spark_gpu.py               # THE current full-scale path: v006 prepare, GPU NN training
│                              #   (TorchDistributor), GPU XGBoost (xgboost.spark), predict_batch_udf scoring
├── feature_importance.py / feature_loco.py / feature_effects.py / feature_sage.py
│                              # Spark + GPU feature-importance study (EXP-037..042)
├── spark_bench.py             # THE runtime benchmarks (EXP-043/044): scaling, threads, shuffle, partitions
└── calendars/                 # curated holiday/school-break dates (fingerprinted)
notebooks/                     # bounded Spark aggregates only (no raw data in driver memory)
reports/spark_eda/             # exploration evidence + verification.md
reports/spark_bench/           # scaling.json, shuffle_partitioning.json (EXP-043/044)
reports/modeling/              # modeling + evaluation reports by stage
visualizations/pipeline-overview.html   # one-page pipeline diagram — great discussion opener
```

## 4. Big-data design decisions worth defending

1. **Spark end to end** (owner decision, 2026-12-05): no stage silently falls back to pandas. Driver-side extracts are strictly bounded (`bounded_rows`, limit 10,000) — no unbounded `collect()` / `toPandas()`.
2. **Pinned runtime**: checksum-pinned Eclipse Temurin Java 21 under `data/tools/` (system Java untouched), Spark 4.3.0, pandas 2.3.3 pinned to Spark's support matrix (`spark-runtime.json`, `runtime.py`).
3. **Parquet with partitioning by split** (`v006/split=train|validation|test`): column pruning, splittable reads, immutable raw inputs, reproducible staged builds (v001 → v006, each with a manifest).
4. **Shuffle files on the Linux filesystem** (`~/.cache/citibike-spark/shuffle`), not the NTFS data mount — measured NTFS writes are several times slower; the benchmark shows the write path matters.
5. **GPU through Spark, not around it**: `TorchDistributor` (`local_mode=True, use_gpu=True`) and `xgboost.spark` (`device=cuda`) keep the big-data engine in charge; the training process streams Parquet shards into ~3.5 GB of GPU memory so host memory stays bounded. Scoring uses Spark `predict_batch_udf`.

## 5. The big-data experiments (EXP-043, EXP-044) — what to show

Reports: `reports/spark_bench/scaling.json` and `shuffle_partitioning.json`. Method: pipeline-shaped jobs on k of the 64 **hash-shuffled** v006 train shards (every subset is a uniform row mix), one warmup + three measured runs, wall time plus **event-log stage evidence** (task counts, shuffle bytes, spill, per-task run times). No spill in any run.

### Scalability (EXP-043)

| Rows | scan | aggregate | shuffle_write |
|---:|---:|---:|---:|
| 698K | 0.139 s | 0.265 s | 0.864 s |
| 2.79M | 0.095 s | 0.312 s | 1.234 s |
| 11.16M | 0.100 s | 0.750 s | 5.003 s |
| 44.62M (full) | 0.159 s | 1.093 s | **16.697 s** |

- **Export write scales near-linearly**: log-log slope **0.74**; it moves a **4.56 GB** full-column shuffle and writes 901 MB. This is the pipeline's dominant data cost — exactly the stage a distributed engine exists for.
- **Aggregation absorbs row growth** (slope 0.37): partial aggregation reduces 44.6M rows to a **70.4 MB** shuffle — the shuffle is bound by group cardinality (station × hour), not rows. A textbook map-side combine story.
- **Column-pruned warm scans are nearly free** (slope 0.03) — and a nice anecdote: a bare Parquet `count()` answers from footers alone (0.08 s for 11M rows), which is why the benchmark's scan job sums two columns instead.
- **Thread scaling**: on 11.16M rows, speedup over `local[4]` plateaus at 8–16 threads (aggregate 1.77×, write 1.2–1.4×); parallel efficiency 0.2–0.4 at 16+. Fixed driver + mount-I/O costs dominate beyond.

### Shuffle & partitioning (EXP-044)

- `spark.sql.shuffle.partitions` sweep (AQE off): **flat optimum 12–96** (0.33 s); 4 partitions straggler-bound; 384 costs +27% in per-task overhead. **Zero spill anywhere.**
- **AQE evidence**: at the default 192, adaptive execution coalesces the post-shuffle stage to **25 tasks** (visible in the event log) and matches the best manual setting.
- **The export-shard surprise**: writing into n repartition targets — n=64: 4.2 s, **n=128: 6.9 s (slower!)**, **n=256: 2.4 s (~3× faster)**, stable across three reps and two full runs. The dominant stage is the 1.14 GB repartition **shuffle write**, not the Parquet write. Interpretation: n ≤ 200 uses the **bypass-merge shuffle writer** (n concurrent open files per map task, degrading with n); n = 256 crosses `spark.shuffle.sort.bypassMergeThreshold` (200) and switches to the serialized sort-based writer. A concrete, reproducible distributed-systems effect, measured inside our own pipeline.

### Suggested show order for the discussion

1. Open `visualizations/pipeline-overview.html` — the one-picture story.
2. Data volumes (table above) — "3.9 billion records, 340.9M trips, all in Spark".
3. Scaling table + slopes — near-linear where it should be.
4. AQE task-count evidence (192 → 25) — Spark re-optimizing at runtime.
5. The bypass-merge finding — a real performance cliff inside the pipeline, found by benchmarking.
6. Close with the discipline: pinned runtime, fingerprinted datasets, bounded driver extracts, event-log evidence instead of anecdotes.

## 6. How the MLlib training actually ran — parallel vs sequential (study 002)

The course-assignment study (`002-spark-mllib-partition-experiment`) is the place where the **parallel/sequential structure of distributed training** is visible and measured. This is the part a big-data instructor enjoys most, so know it cold.

**What was parallel.** Everything Spark does *within* a step, across the 8 cores of `local[8]`:
- The repartition shuffle (measured: ~206.5 MB shuffle bytes for every explicit layout).
- The predict pass over the test RDD (evaluation time, ~0.11 s LR / ~0.55 s tree, flat across layouts).
- The per-partition work **inside** training: for `LogisticRegressionWithLBFGS`, each of the 8 cores computes a partial gradient over its partition of the 1.6M-row training RDD; Spark `treeAggregate`s the partials. For `DecisionTree.trainClassifier`, per-partition split statistics are gathered in parallel the same way. Event-log proof: LR training runs 232 tasks at the baseline layout but only 25 at 1 partition — 7 of 8 cores idle in that cell.

**What was sequential.** The control flow between steps, at the driver:
- The **LBFGS loop**: 20 iterations, one after another. Iteration *k+1* needs the gradient from iteration *k*, so no amount of partitioning can overlap them. Partitions buy data-parallelism *inside* a step; the loop *between* steps is inherently sequential (bulk-synchronous parallel).
- The **tree's node decisions**: level-by-level split decisions made sequentially at the driver as the tree grows; parallelism is in gathering the stats, not in deciding.
- The **sweep itself**: cells and their 3 timed repetitions run one at a time, on purpose, so one cell cannot steal another's cores.

**How partitions entered training.** Both RDD learners consume `RDD[LabeledPoint]`, so the input partitioning *is* the unit of parallel work. Only that changed across the grid: repartition to P ∈ {1, 8, 16, 17} plus the unchanged baseline (7 partitions as persisted), on the same frozen rows (seed-42 split made before any repartition), same 17 features, same fixed model settings. The 2C and 2C+1 layouts come from the old MapReduce-era sizing trick: an odd (near-prime) reducer count like 17 keeps hash-partitioned groups from aligning with the core count and piling onto the same cores.

**Two model families, on purpose.** LR (iterative, gradient-based: parallelism pays per iteration, 20 times over) vs decision tree (non-iterative: parallelism pays once, in stats gathering). The partition effects turned out the same for both, which is a stronger result than one family alone.

## 7. Questions to expect (with answers)

- **Why Spark on one machine instead of a cluster?** Owner decision: local execution unless approved otherwise. The volumes (billions of raw records, 44.6M-row training table) exceed single-node pandas regardless; Spark also gives the partitioning, shuffle and UDF machinery the GPU path needs. The thread-scaling benchmark shows what one node can and cannot do.
- **Why Parquet?** Column pruning (the scan job shows it), splittable partitions, typed schemas, partitioned by split so the sealed test set is physically separate. CSV would be several times larger and slower.
- **What is a shuffle here?** Every groupBy/repartition: the export step hashes 44.6M rows by xxhash64 into 64 shards — the benchmark caught it moving 4.56 GB.
- **How do you know it scales?** EXP-043: measured slope 0.74 for the heavy stage, plus task/shuffle-byte evidence per stage from Spark event logs — not extrapolation.
- **Why is 128 shards slower than 256?** The bypass-merge writer threshold (200): below it, each map task keeps n open shuffle files; above it, Spark sorts serialized records and writes sequentially. Reproduced twice.
- **What would break at 10× the data?** Driver memory is the fixed bottleneck (bounded extracts are enforced); shuffle and Parquet stages scale near-linearly; the GPU trainer streams shards, so it needs no more host memory. Spill stays zero in every measured run.
- **Where is the raw data?** On disk under `data/` (Git-ignored), fingerprinted in `.dskit/.../artifacts/manifest.md`; nothing raw is committed.
