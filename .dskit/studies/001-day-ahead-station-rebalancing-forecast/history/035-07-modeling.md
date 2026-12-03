<!-- History entry: 035; IBM step: 07; Created: 2026-12-03T11:02:42+00:00; Reason: Compare a three-layer count network with the original architecture -->

# 07 — Modeling: Three-layer neural count forecast

EXP-013 compares a feed-forward network with three 64-neuron hidden layers and ReLU activation against the 64–32 network from EXP-012. Both produce two positive trip counts through Softplus. Fit the new architecture on the same 44,618,527 v005 training rows and 17 inputs, with five epochs, batch size 8,192, seed 42, and Adam with Poisson loss. XGBoost is outside this experiment.

Score every one of the same 9,494,606 validation rows. Use mean validation MAE across the targets as the primary measure. Compare with both the original network and the four-week history benchmark. Report departure and arrival MAE and RMSE, plus empty and full slices. Leave test sealed.
