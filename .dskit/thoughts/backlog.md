# Thought Backlog

This is a parking area for promising ideas that are not approved work. Capture
ideas with `dskit thought`. A thought becomes part of a study only after its
evidence, tradeoffs, and decision are recorded in the appropriate IBM stage.


## TH-20261129-d29c62 — Proposed

- Captured: 2026-11-29T19:37:46+00:00
- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Thought: Test day-ahead weather forecasts as an extra input; needs owner approval because the stated input is 14 days of history, and only forecasts issued before 00:00 may be used.
- Evidence needed: Not assessed
- Decision: Not evaluated

## TH-20261207-89c497 — Proposed

- Captured: 2026-12-07T00:00:09+00:00
- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Thought: Reduced-input retraining: EXP-039 shows is_weekend, the four days_since_previous inputs and (for Track B) the variances can be dropped without measurable loss, and all 13 calendar inputs are worth only 0.017-0.025 MAE after retraining. Test a reduced set (two means, two variances, hour, month, five active-today flags) against the full model with several seeds under a pre-registered rule, before any test unseal.
- Evidence needed: Not assessed
- Decision: Not evaluated

## TH-20261210-bf20ce — Proposed

- Captured: 2026-12-10T09:20:11+00:00
- Study: `.dskit/studies/001-day-ahead-station-rebalancing-forecast`
- Thought: Export-shard shuffle writer: EXP-044 shows the v006 export repartition(64) uses the bypass-merge shuffle writer (n=128 even slower; n=256, above the bypassMergeThreshold of 200, is ~3x faster at 2.4s vs 4.2s for the dominant 1.14GB shuffle stage). Raising the export shard count above 200 or lowering spark.shuffle.sort.bypassMergeThreshold could cut export time, but changes the dataset layout (new v006+ version) and downstream shard consumers (GPU loader, SHARDS config). Assess only if the export step becomes a bottleneck again.
- Evidence needed: Not assessed
- Decision: Not evaluated
