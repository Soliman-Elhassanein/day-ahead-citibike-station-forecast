<!-- History entry: 008; IBM step: 08; Created: 2026-12-16T13:25:00+00:00; Reason: EXP-002 completed: 30 timed cells, no failures; evaluating against the predeclared acceptance rules before assembling deliverables. -->

# 08 — Evaluation: spark-mllib-partition-experiment

Status: Complete

## What Was Evaluated

EXP-002 (link: experiments/EXP-002.md): 30 timed cells — two models × five layouts × three repetitions — on the frozen splits (ART-003/ART-004), against the predeclared acceptance rules in history/007-07-modeling.md. Raw table: ART-007; summary: ART-008; plots: ART-009/010/011.

## Runtime Findings (primary)

1. **Under-parallelization is the only big effect.** At 1 input partition, training medians are 5.61 s (LR) and 4.24 s (tree) vs ≤ 2.02 s everywhere else — 2.7×–3.6× slower, consistent across repetitions (spreads ≤ 0.13 s). Event-log evidence: LR training runs 25 tasks at 1 partition vs 232 at the baseline; with C = 8 cores, 7 of 8 sit idle.
2. **No speedup from finer partitioning between 8, 16, and 17.** Training medians differ by ≤ 0.11 s (LR: 2.02 / 1.93 / 1.93; tree: 1.21 / 1.13 / 1.11), overlapping their spreads; task counts double (LR: 255 → 485) without time benefit. This is the assignment's "a careful experiment that finds no speedup is a valid result" case: at ~1.6 M rows × 17 features, each partition's work is already large enough to keep 8 cores busy; more partitions only add task and shuffle overhead.
3. **The unchanged baseline is fastest overall** (combined 2.28 s LR / 1.71 s tree vs ≥ 3.15 s / 2.87 s for explicit layouts) — but for a mechanical reason: its preparation is free because the base RDDs are already persisted, while every explicit layout pays a ~206.5 MB repartition shuffle (event-log shuffle bytes) that never pays back in training time. The baseline's *training* time (1.56 s / 0.63 s) sits in the same band as the parallel explicit layouts. We report this honestly instead of claiming a partition-count win for the baseline.
4. **Which setting is fastest, and consistency:** baseline by combined time for both models; among explicit layouts, 16–17 edge 8 by ≤ 0.11 s in training for both models, but the advantage is not consistent across repetitions or models — no actionable winner.
5. **Preparation vs training vs evaluation:** preparation is layout-bound (0 s baseline vs ~1.1–1.3 s explicit); training is bound-bound (1-partition penalty); evaluation is flat (~0.11 s LR / ~0.55 s tree) and insensitive to layout.

## Predictive Findings (guardrail)

- **Logistic regression**: accuracy 0.9423, recall₀ 0.9865, recall₁ 0.5170, balanced accuracy 0.7518 — *identical to reported precision in every layout and repetition* (LBFGS sees the same records regardless of partitioning; the model is layout-invariant).
- **Decision tree**: accuracy 0.9450–0.9457, recall₁ 0.606–0.637, balanced accuracy 0.794–0.807 — small layout-to-layout variation. Cause: mllib's tree binning aggregates per-partition feature summaries, so repartitioning can shift bin boundaries and slightly change the fitted tree. Guardrail holds: no material change, and the variation is explained, not hidden.
- The tree beats LR on balanced accuracy (0.80 vs 0.75) and recall₁ (0.62 vs 0.52) at equal accuracy — expected for a non-linear model on calendar/history features; recorded as a model observation, not a layout effect.

## Uncertainty and Robustness

- Three timed repetitions per cell after untimed warm-ups; spreads are tight for non-baseline cells (≤ 0.2 s) and a bit wider for baseline train (1.36–2.77 s LR) — the baseline's cached-data path shows occasional scheduling noise; medians reported.
- Event-log evidence (tasks, shuffle bytes, executor-run spread) backs every timing claim; no spill in any measured window.
- Environment caveats: native BLAS unavailable (JVM fallback, constant across cells), shared machine, local[8] fixed. All comparisons are within-session and within-layout pairs, so the caveats do not threaten the conclusions.

## Generalizability and Limitations

- Conclusions are for `local[8]`, ~2 M rows, 17 dense features, two specific mllib learners. No claim is made about clusters, larger data, or other model families; the assignment's scope is exactly this controlled setting.
- The label is a 90th-percentile proxy; class imbalance (~9.4%) means accuracy alone would flatter both models — hence balanced accuracy and per-class recall are reported everywhere.
- Median imputation and the row-level (not date-blocked) split are inherited simplifications, stated in the notebook.

## Verdict Against the Predeclared Rules

1. Runtime conclusion per model: PASS — single-partition slowdown is real and consistent; no other layout is consistently fastest.
2. Predictive stability across layouts: PASS — LR identical, tree within a small explained band.
3. "No speedup is a valid result": this is that result, with Spark evidence for why (task counts, shuffle bytes, flat per-task scaling at this size).

## Next

Stage 9 (Deployment for coursework = deliverables): assemble the reproducible notebook in the assignment's required section order, then the 15-minute presentation.
