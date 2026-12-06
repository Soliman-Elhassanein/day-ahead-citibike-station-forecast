"""Checks for the permutation-importance mechanics."""

import unittest

from citibike_spark.feature_importance import GROUPS, importance_bootstrap, permute
from citibike_spark.model_grid import FEATURES
from citibike_spark.runtime import session


class PermutationTests(unittest.TestCase):
    def test_permute_moves_whole_donor_rows(self):
        spark = session(threads=2, memory="2g")
        donors = [3, 0, 4, 1, 2]
        frame = spark.createDataFrame(
            [(i, donors[i], float(i), 10.0 * i, f"k{i}") for i in range(5)],
            ["_row", "_donor", "a", "b", "key"],
        )
        out = {r["key"]: r for r in permute(frame, ["a", "b"]).collect()}
        source = {d: i for i, d in enumerate(donors)}
        for i in range(5):
            row = out[f"k{i}"]
            # Row i receives both columns from the same row whose donor slot is i.
            self.assertEqual(row["a"], float(source[i]))
            self.assertEqual(row["b"], 10.0 * source[i])

    def test_groups_cover_every_feature(self):
        singles = {f for name, cols in GROUPS.items() if not name.startswith("all_") for f in cols}
        self.assertEqual(singles, set(FEATURES))
        self.assertEqual(set(GROUPS["all_history"]) | set(GROUPS["all_calendar"]), set(FEATURES))

    def test_importance_rise_and_interval(self):
        base = {
            f"d{d}": {"n": 10, "m__departures__abs": 10.0, "m__arrivals__abs": 20.0}
            for d in range(20)
        }
        permuted = {
            f"d{d}": {"n": 10, "m__departures__abs": 14.0, "m__arrivals__abs": 20.0}
            for d in range(20)
        }
        out = importance_bootstrap(base, permuted, ["m"], reps=100)["m"]
        self.assertAlmostEqual(out["mae_rise"], 0.2)
        self.assertAlmostEqual(out["mae_rise_ci95"]["low"], 0.2)
        self.assertAlmostEqual(out["per_target_mae_rise"]["departures"], 0.4)
        self.assertAlmostEqual(out["per_target_mae_rise"]["arrivals"], 0.0)
        self.assertAlmostEqual(out["relative_rise"], 0.2 / 1.5)

    def test_importance_rejects_lost_dates(self):
        base = {"d0": {"n": 1, "m__departures__abs": 1.0, "m__arrivals__abs": 1.0}}
        with self.assertRaises(ValueError):
            importance_bootstrap(base, {}, ["m"])


if __name__ == "__main__":
    unittest.main()
