"""Checks for the EXP-038..042 feature-importance mechanics on small inputs."""

import math
import unittest

import numpy as np
import torch

from citibike_spark.feature_effects import accumulate, bin_index
from citibike_spark.feature_importance import (
    _aux_column,
    cell_errors,
    conditional_replace,
    merge_cells,
    per_date,
    rank_agreement,
    scoring_jobs,
)
from citibike_spark.feature_loco import DROP_GROUPS, blank
from citibike_spark.feature_sage import PLAYER_SETS, coalition_loss, sage_chunk
from citibike_spark.model_grid import FEATURES
from citibike_spark.runtime import session


class ConditionalPermutationTests(unittest.TestCase):
    def test_residual_swap_rounds_clips_and_keeps_missing(self):
        spark = session(threads=2, memory="2g")
        # Row i takes the residual of the row whose _donor is i.
        rows = [
            (0, 1, 3.0, 2.6),  # residual 0.4
            (1, 2, 10.0, 9.0),  # residual 1.0
            (2, 0, float("nan"), 5.0),  # missing: stays missing, residual null
        ]
        frame = spark.createDataFrame(rows, ["_row", "_donor", "x", _aux_column("x")])
        bounds = {"x": {"min": 0.0, "max": 9.5, "integer": True}}
        out = {r["_row"]: r["x"] for r in conditional_replace(bounds)(frame, ["x"]).collect()}
        # Row 0 gets donor row 2's residual (null -> 0): round(2.6) = 3.
        self.assertEqual(out[0], 3.0)
        # Row 1 gets row 0's residual 0.4: round(9.4) = 9.
        self.assertEqual(out[1], 9.0)
        self.assertTrue(math.isnan(out[2]))
        bounds["x"]["integer"] = False
        out = {r["_row"]: r["x"] for r in conditional_replace(bounds)(frame, ["x"]).collect()}
        self.assertAlmostEqual(out[1], 9.4, places=5)

    def test_scoring_jobs_separate_xgboost_and_merge_back(self):
        chosen = {
            "a": ("nn", [], "mean"),
            "b": ("xgboost", None, None),
            "c": ("baseline", None, None),
        }
        jobs = scoring_jobs(chosen)
        self.assertEqual([sorted(j) for j in jobs], [["a", "c"], ["b"]])
        merged = merge_cells([{("d", 1): {"n": 2, "a__x": 1.0}}, {("d", 1): {"n": 2, "b__x": 3.0}}])
        self.assertEqual(merged[("d", 1)], {"n": 2, "a__x": 1.0, "b__x": 3.0})
        with self.assertRaises(ValueError):
            merge_cells([{("d", 1): {"n": 2}}, {("d", 1): {"n": 3}}])
        with self.assertRaises(ValueError):
            merge_cells([{("d", 1): {"n": 2}}, {("d", 2): {"n": 2}}])

    def test_cells_keep_original_hour_when_hour_is_permuted(self):
        spark = session(threads=2, memory="2g")
        frame = spark.createDataFrame(
            [("2025-01-01", 8, 0, 1.0, 1.0, 2.0, 2.0), ("2025-01-01", 0, 8, 3.0, 3.0, 3.0, 3.0)],
            "forecast_date_ny string, target_hour_ny int, _cell_hour int, departures double, "
            "arrivals double, md double, ma double",
        ).selectExpr("*", "named_struct('departures', md, 'arrivals', ma) as m")
        cells = cell_errors(frame, ["m"])
        self.assertEqual(cells[("2025-01-01", 0)]["m__departures__abs"], 1.0)
        self.assertEqual(cells[("2025-01-01", 8)]["m__departures__abs"], 0.0)

    def test_per_date_collapses_selected_hours(self):
        cells = {
            ("2025-01-01", 0): {"n": 2, "m__departures__abs": 1.0},
            ("2025-01-01", 8): {"n": 3, "m__departures__abs": 2.0},
            ("2025-01-02", 8): {"n": 5, "m__departures__abs": 4.0},
        }
        out = per_date(cells, lambda day, hour: hour == 8)
        self.assertEqual(out["2025-01-01"], {"n": 3, "m__departures__abs": 2.0})
        self.assertEqual(sum(r["n"] for r in per_date(cells).values()), 10)

    def test_rank_agreement_of_identical_and_reversed_orders(self):
        rises = np.arange(len(FEATURES), dtype=float)
        results = {
            f: {"models": {"a": {"mae_rise": r}, "b": {"mae_rise": -r}}}
            for f, r in zip(FEATURES, rises, strict=True)
        }
        out = rank_agreement(results, ["a", "b"])
        self.assertAlmostEqual(out["spearman"]["a"]["a"], 1.0)
        self.assertAlmostEqual(out["spearman"]["a"]["b"], -1.0)
        self.assertEqual(out["top5"]["a"][0], FEATURES[-1])


class AleTests(unittest.TestCase):
    def test_linear_effect_is_recovered_and_centred(self):
        edges = [0.0, 1.0, 2.0, 3.0]
        counts = [10, 10, 10]
        # f(x) = 2x: each bin's mean difference is 2 per unit width.
        values = accumulate(edges, counts, [2.0 * c for c in counts])
        np.testing.assert_allclose(np.diff(values), [2.0, 2.0, 2.0])
        mids = (values[:-1] + values[1:]) / 2
        self.assertAlmostEqual(float((mids * np.array(counts)).sum()), 0.0)

    def test_bin_index_puts_minimum_in_first_bin(self):
        spark = session(threads=2, memory="2g")
        frame = spark.createDataFrame([(0.0,), (1.0,), (1.5,), (3.0,)], ["x"])
        out = [
            r["b"] for r in frame.select(bin_index("x", [0.0, 1.0, 2.0, 3.0]).alias("b")).collect()
        ]
        self.assertEqual(out, [1, 1, 2, 3])


class SageTests(unittest.TestCase):
    def test_contributions_sum_to_loss_drop_and_find_the_used_feature(self):
        torch.manual_seed(0)
        x = torch.rand(64, 3)
        y = (5.0 * x[:, :1]).repeat(1, 2)
        background = torch.rand(16, 3)

        def predict(rows):
            return {"m": (5.0 * rows[:, :1]).repeat(1, 2)}

        members = torch.eye(3, dtype=torch.bool)
        orders = torch.stack([torch.randperm(3) for _ in range(64)])
        contrib, empty, full = sage_chunk(predict, x, y, background, members, orders)
        np.testing.assert_allclose(
            contrib["m"].sum(dim=1).numpy(), (empty["m"] - full["m"]).numpy(), atol=1e-5
        )
        self.assertTrue(torch.allclose(full["m"], torch.zeros(64)))
        means = contrib["m"].mean(dim=0)
        self.assertGreater(float(means[0]), 0.1)
        self.assertAlmostEqual(float(means[1]), 0.0, places=6)

    def test_full_mask_uses_the_row_only(self):
        x = torch.tensor([[1.0, 2.0]])
        y = torch.tensor([[3.0, 3.0]])
        background = torch.tensor([[100.0, 100.0], [200.0, 200.0]])

        def predict(rows):
            return {"m": rows.sum(dim=1, keepdim=True).repeat(1, 2)}

        loss = coalition_loss(predict, x, y, background, torch.ones(1, 2, dtype=torch.bool))
        self.assertAlmostEqual(float(loss["m"][0]), 0.0)

    def test_group_players_cover_every_feature_once(self):
        members = [f for cols in PLAYER_SETS["group"] for f in cols]
        self.assertEqual(sorted(members), sorted(FEATURES))


class LocoTests(unittest.TestCase):
    def test_blank_sets_only_listed_columns_to_nan(self):
        spark = session(threads=2, memory="2g")
        frame = spark.createDataFrame([(1.0, 2.0)], ["a", "b"])
        row = blank(frame, ["a"]).first()
        self.assertTrue(math.isnan(row["a"]))
        self.assertEqual(row["b"], 2.0)

    def test_drop_groups_name_real_features(self):
        for columns in DROP_GROUPS.values():
            self.assertTrue(set(columns) <= set(FEATURES))


if __name__ == "__main__":
    unittest.main()
