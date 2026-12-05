"""Checks that the Spark pipeline matches the NumPy reference math."""

import unittest

import numpy as np

from citibike_spark.model_grid import FEATURES
from citibike_spark.nn_models import fit_feature_stats
from citibike_spark.runtime import session
from citibike_spark.spark_gpu import date_bootstrap, train_stats


class SparkStatsTests(unittest.TestCase):
    def test_spark_train_stats_match_numpy(self):
        rng = np.random.default_rng(0)
        rows = 400
        x = rng.gamma(2.0, 3.0, size=(rows, len(FEATURES))).astype(np.float32)
        x[:, FEATURES.index("target_hour_ny")] = rng.integers(0, 24, rows)
        x[:, FEATURES.index("is_weekend")] = rng.integers(0, 2, rows)
        for name in ("departures_mean_4w", "arrivals_variance_4w", "days_until_next_summer_break"):
            x[rng.random(rows) < 0.2, FEATURES.index(name)] = np.nan
        y = rng.poisson(2.0, size=(rows, 2)).astype(np.float32)
        expected = fit_feature_stats(x, y, FEATURES)

        spark = session(threads=2, memory="2g")
        records = [
            (
                *(None if np.isnan(v) else float(v) for v in row),
                int(t[0]),
                int(t[1]),
            )
            for row, t in zip(x, y, strict=True)
        ]
        frame = spark.createDataFrame(records, [*FEATURES, "departures", "arrivals"])
        actual = train_stats(frame)
        for key, values in expected.items():
            np.testing.assert_allclose(actual[key], values, rtol=1e-9, err_msg=key)

    def test_date_bootstrap_paired_delta_sign(self):
        per_date = [
            {
                "n": 10,
                **{
                    f"four_week__{t}__{s}": v
                    for t in ("departures", "arrivals")
                    for s, v in (("abs", 20.0 + d), ("sq", 50.0), ("err", 1.0))
                },
                **{
                    f"model__{t}__{s}": v
                    for t in ("departures", "arrivals")
                    for s, v in (("abs", 15.0 + d), ("sq", 40.0), ("err", 0.0))
                },
            }
            for d in range(30)
        ]
        out = date_bootstrap(per_date, ["four_week", "model"], reps=200)
        delta = out["paired_mae_deltas"]["model - four_week"]
        self.assertAlmostEqual(delta["low"], -0.5)
        self.assertAlmostEqual(delta["high"], -0.5)
        self.assertEqual(delta["share_below_zero"], 1.0)


if __name__ == "__main__":
    unittest.main()
