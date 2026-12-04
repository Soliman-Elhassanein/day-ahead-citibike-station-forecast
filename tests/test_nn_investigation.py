"""Focused checks for NN investigation guardrails, scoring, and exact discrete medians."""

import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

from citibike_spark.model_grid import FEATURES, score
from citibike_spark.nn_eval import (
    _read_labeled_split,
    nb_exact_median,
    poisson_exact_median,
    score_extended,
    validate_feature_names,
    zinb_exact_median,
)
from citibike_spark.nn_models import (
    BasicStandardizedMLP,
    DateSafeFeatureFrontend,
    DateSafeTwoTowerModel,
    NormalizedMLP,
    RichFeatureFrontend,
    build_model,
    fit_feature_stats,
    l1_loss_fn,
    nb_loss_fn,
    poisson_loss_fn,
    smooth_l1_loss_fn,
    zinb_loss_fn,
)


def _exact_poisson_median(lam: float) -> int:
    if lam <= 0.0:
        return 0
    cdf = 0.0
    for k in range(500):
        cdf += math.exp(-lam + k * math.log(lam) - math.lgamma(k + 1))
        if cdf >= 0.5:
            return k
    raise RuntimeError(f"Exceeded range for lam={lam}")


def _exact_nb_median(mu: float, r: float, pi: float = 0.0) -> int:
    if pi >= 0.5 or mu <= 0.0:
        return 0
    log_q = math.log(r / (r + mu))
    log_omq = math.log(mu / (r + mu))
    cdf = pi
    for k in range(1000):
        log_nb = (
            math.lgamma(k + r)
            - math.lgamma(r)
            - math.lgamma(k + 1)
            + r * log_q
            + (k * log_omq if k > 0 else 0.0)
        )
        cdf += (1.0 - pi) * math.exp(log_nb)
        if cdf >= 0.5:
            return k
    raise RuntimeError(f"Exceeded range for mu={mu}, r={r}, pi={pi}")


class GuardrailTests(unittest.TestCase):
    def test_test_split_access_rejected(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            self.assertRaisesRegex(ValueError, "sealed or invalid"),
        ):
            _read_labeled_split(Path(folder), "test", 10, FEATURES)

    def test_forbidden_and_duplicate_features_rejected(self):
        for bad in ("station_id", "was_empty", "was_full", "status_readings"):
            with self.assertRaisesRegex(ValueError, "Forbidden input features"):
                validate_feature_names((bad,))
        with self.assertRaisesRegex(ValueError, "Duplicate features"):
            validate_feature_names(("target_hour_ny",))
        self.assertEqual(
            validate_feature_names(("departure_weeks_observed",)),
            (*FEATURES, "departure_weeks_observed"),
        )


class ScoringAndMedianTests(unittest.TestCase):
    def test_score_extended_matches_base_score_and_diagnostics(self):
        x = np.zeros((4, len(FEATURES)), dtype=np.float32)
        dep_m_idx = FEATURES.index("departures_mean_4w")
        dep_v_idx = FEATURES.index("departures_variance_4w")
        hol_idx = FEATURES.index("days_until_next_holiday")
        hr_idx = FEATURES.index("target_hour_ny")

        x[0, dep_m_idx] = np.nan
        x[0, dep_v_idx] = np.nan
        x[0, hol_idx] = 0.0
        x[0, hr_idx] = 2.0  # night_0_5
        x[1, dep_m_idx] = 0.0
        x[1, dep_v_idx] = np.nan
        x[1, hol_idx] = 5.0
        x[1, hr_idx] = 8.0  # rush_hr
        x[2, dep_m_idx] = 3.0
        x[2, dep_v_idx] = 2.0
        x[2, hol_idx] = 3.0
        x[2, hr_idx] = 18.0  # rush_hr
        x[3, dep_m_idx] = 1.0
        x[3, dep_v_idx] = 0.5
        x[3, hol_idx] = 0.0
        x[3, hr_idx] = 12.0

        targets = np.array([[1.0, 0.0], [0.0, 2.0], [4.0, 3.0], [2.0, 1.0]], dtype=np.float32)
        preds = np.array([[2.0, 1.0], [0.5, 1.0], [3.0, 3.0], [1.0, 2.0]], dtype=np.float32)
        base_preds = np.ones_like(targets)
        slices = {
            "empty": np.array([True, False, False, False]),
            "full": np.array([False, True, False, True]),
        }

        base_ref = score(targets, base_preds, slices)
        expected_base = score(targets, preds, slices, baseline=base_ref)
        ext = score_extended(targets, preds, x, FEATURES, slices, baseline=base_ref)

        self.assertAlmostEqual(ext["all"]["mean_mae"], expected_base["all"]["mean_mae"])
        self.assertAlmostEqual(
            ext["all"]["mae_delta_vs_four_week"], expected_base["all"]["mae_delta_vs_four_week"]
        )
        self.assertAlmostEqual(ext["all"]["mean_bias"], (preds - targets).mean())
        self.assertEqual(ext["diagnostics"]["history_nan"]["rows"], 1)
        self.assertEqual(ext["diagnostics"]["history_zero"]["rows"], 1)
        self.assertEqual(ext["diagnostics"]["var_nan"]["rows"], 2)
        self.assertEqual(ext["diagnostics"]["holiday"]["rows"], 2)
        self.assertEqual(ext["diagnostics"]["night_0_5"]["rows"], 1)
        self.assertEqual(ext["diagnostics"]["rush_hr"]["rows"], 2)
        self.assertAlmostEqual(ext["diagnostics"]["holiday"]["departures_mae"], 1.0)

    def test_exact_poisson_nb_and_zinb_medians(self):
        lams = [0.0, 0.2, 0.69, 0.693147, 0.70, 2.5, 12.3, 80.0]
        lam_t = torch.tensor(lams, dtype=torch.float32)
        got_pois = poisson_exact_median(lam_t).tolist()
        for lam, got in zip(lams, got_pois, strict=True):
            self.assertEqual(int(got), _exact_poisson_median(lam), msg=f"lam={lam}")

        nb_cases = [
            (0.0, 1.0),
            (0.5, 0.3),
            (0.8, 0.5),
            (1.5, 2.0),
            (6.0, 0.8),
            (18.0, 5.0),
            (45.0, 20.0),
        ]
        mu_t = torch.tensor([m for m, _ in nb_cases], dtype=torch.float32)
        r_t = torch.tensor([r for _, r in nb_cases], dtype=torch.float32)
        got_nb = nb_exact_median(mu_t, r_t).tolist()
        for (mu, r), got in zip(nb_cases, got_nb, strict=True):
            self.assertEqual(int(got), _exact_nb_median(mu, r), msg=f"mu={mu}, r={r}")

        zinb_cases = [
            (0.0, 2.0, 1.5),
            (0.3, 2.0, 1.5),
            (0.49, 5.0, 2.0),
            (0.50, 10.0, 3.0),
            (0.80, 15.0, 4.0),
            (0.20, 0.5, 0.5),
        ]
        pi_t = torch.tensor([p for p, _, _ in zinb_cases], dtype=torch.float32)
        zmu_t = torch.tensor([m for _, m, _ in zinb_cases], dtype=torch.float32)
        zr_t = torch.tensor([r for _, _, r in zinb_cases], dtype=torch.float32)
        got_zinb = zinb_exact_median(pi_t, zmu_t, zr_t).tolist()
        for (pi, mu, r), got in zip(zinb_cases, got_zinb, strict=True):
            self.assertEqual(int(got), _exact_nb_median(mu, r, pi), msg=f"pi={pi}, mu={mu}, r={r}")


class Branch1ModelTests(unittest.TestCase):
    def _synthetic_batch(self):
        rng = np.random.default_rng(7)
        x = np.zeros((16, len(FEATURES)), dtype=np.float32)
        idx = {name: i for i, name in enumerate(FEATURES)}
        x[:, idx["target_hour_ny"]] = rng.integers(0, 24, size=16)
        x[:, idx["day_of_week"]] = rng.integers(1, 8, size=16)
        x[:, idx["month"]] = rng.integers(1, 13, size=16)
        x[:, idx["is_weekend"]] = rng.integers(0, 2, size=16)
        for name in (
            "days_since_previous_holiday",
            "days_until_next_holiday",
            "days_until_next_summer_break",
            "days_since_previous_small_break",
            "days_until_next_small_break",
            "days_since_previous_medium_break",
            "days_until_next_medium_break",
            "days_since_previous_large_break",
            "days_until_next_large_break",
        ):
            x[:, idx[name]] = rng.integers(0, 120, size=16)
        x[:, idx["departures_mean_4w"]] = rng.uniform(0.0, 20.0, size=16)
        x[:, idx["arrivals_mean_4w"]] = rng.uniform(0.0, 20.0, size=16)
        x[:, idx["departures_variance_4w"]] = rng.uniform(0.0, 50.0, size=16)
        x[:, idx["arrivals_variance_4w"]] = rng.uniform(0.0, 50.0, size=16)
        # Inject missing values and exact zeros
        x[0, idx["departures_mean_4w"]] = np.nan
        x[0, idx["departures_variance_4w"]] = np.nan
        x[1, idx["departures_mean_4w"]] = 0.0
        x[2, idx["days_until_next_summer_break"]] = np.nan
        x[3, idx["days_until_next_holiday"]] = 0.0
        y = rng.integers(0, 15, size=(16, 2)).astype(np.float32)
        return x, y

    def test_frontend_dimensions_and_nan_handling(self):
        x, y = self._synthetic_batch()
        stats = fit_feature_stats(x, y, FEATURES)
        frontend = RichFeatureFrontend(FEATURES, stats)
        self.assertEqual(frontend.output_dim, 52)
        raw = torch.tensor(x)
        cont, cat_flags = frontend.encode_parts(raw)
        self.assertEqual(cont.shape, (16, 17))
        self.assertEqual(cat_flags.shape, (16, 35))
        self.assertTrue(torch.isfinite(cont).all())
        self.assertTrue(torch.isfinite(cat_flags).all())
        anchor = frontend.compute_anchor(raw)
        self.assertAlmostEqual(float(anchor[0, 0]), stats["target_mean"][0], places=4)
        self.assertEqual(float(anchor[1, 0]), 0.0)

    def test_basic_and_normalized_mlp_roundtrip_and_grad(self):
        x, y = self._synthetic_batch()
        stats = fit_feature_stats(x, y, FEATURES)
        raw = torch.tensor(x)
        targets = torch.tensor(y)
        for model_type, kwargs in (
            ("basic_log_mlp", {"hidden_widths": (16, 8)}),
            ("normalized_mlp", {"hidden_widths": (16, 8), "dropout": 0.0}),
        ):
            model = build_model(model_type, FEATURES, stats, kwargs)
            self.assertIsInstance(model, (BasicStandardizedMLP, NormalizedMLP))
            loss = poisson_loss_fn(model, raw, targets)
            self.assertTrue(torch.isfinite(loss))
            loss.backward()
            model.eval()
            with tempfile.TemporaryDirectory() as folder:
                ckpt_path = Path(folder) / "model.pt"
                torch.save(
                    {
                        "model": model.state_dict(),
                        "model_type": model_type,
                        "feature_names": FEATURES,
                        "stats": stats,
                        "model_kwargs": kwargs,
                    },
                    ckpt_path,
                )
                loaded = torch.load(ckpt_path, map_location="cpu", weights_only=True)
                rebuilt = build_model(
                    loaded["model_type"],
                    tuple(loaded["feature_names"]),
                    loaded["stats"],
                    loaded["model_kwargs"],
                )
                rebuilt.load_state_dict(loaded["model"])
                rebuilt.eval()
                with torch.inference_mode():
                    self.assertTrue(
                        torch.allclose(model.predict_mean(raw), rebuilt.predict_mean(raw))
                    )


class Branch2ArchitectureTests(unittest.TestCase):
    def test_datesafe_frontend_bounds_far_calendar_distances(self):
        x, y = Branch1ModelTests()._synthetic_batch()
        stats = fit_feature_stats(x, y, FEATURES)
        frontend = DateSafeFeatureFrontend(FEATURES, stats, calendar_noise=0.0)
        frontend.eval()
        self.assertEqual(frontend.cont_dim, 8)
        self.assertEqual(frontend.slot_flags_dim, 28)
        self.assertEqual(frontend.cal_dim, 27)

        pair = np.repeat(x[:1], 4, axis=0)
        med_idx = FEATURES.index("days_since_previous_medium_break")
        pair[0, med_idx] = 144.0
        pair[1, med_idx] = 145.0
        pair[2, med_idx] = 0.0
        pair[3, med_idx] = 1.0
        cont, slot_flags, cal = frontend.encode_streams(torch.tensor(pair))
        self.assertEqual(cont.shape, (4, 8))
        self.assertEqual(slot_flags.shape, (4, 28))
        self.assertEqual(cal.shape, (4, 27))
        self.assertLess((cal[0] - cal[1]).abs().max().item(), 1e-6)
        self.assertGreater((cal[2] - cal[3]).abs().max().item(), 0.1)

    def test_twotower_zero_init_anchor_grads_and_roundtrip(self):
        x, y = Branch1ModelTests()._synthetic_batch()
        stats = fit_feature_stats(x, y, FEATURES)
        raw = torch.tensor(x)
        targets = torch.tensor(y)
        for arch in ("resnet", "plr_resnet", "dcn_resnet"):
            kwargs = {
                "arch": arch,
                "width": 32,
                "num_blocks": 2,
                "dropout": 0.0,
                "calendar_hidden": 16,
                "calendar_dropout": 0.0,
                "calendar_noise": 0.0,
            }
            model = build_model("datesafe_twotower", FEATURES, stats, kwargs)
            self.assertIsInstance(model, DateSafeTwoTowerModel)
            model.eval()
            with torch.inference_mode():
                expected_init = model.frontend.compute_anchor(raw) + 0.05
                self.assertTrue(torch.allclose(model.predict_mean(raw), expected_init, atol=1e-5))

            model.train()
            groups = model.param_groups(1e-3, station_wd=1e-4, calendar_wd=1e-2)
            self.assertEqual(len(groups), 2)
            self.assertEqual(groups[0]["weight_decay"], 1e-4)
            self.assertEqual(groups[1]["weight_decay"], 1e-2)
            loss = poisson_loss_fn(model, raw, targets)
            self.assertTrue(torch.isfinite(loss))
            loss.backward()

            model.eval()
            with tempfile.TemporaryDirectory() as folder:
                ckpt_path = Path(folder) / "model.pt"
                torch.save(
                    {
                        "model": model.state_dict(),
                        "model_type": "datesafe_twotower",
                        "feature_names": FEATURES,
                        "stats": stats,
                        "model_kwargs": kwargs,
                    },
                    ckpt_path,
                )
                loaded = torch.load(ckpt_path, map_location="cpu", weights_only=True)
                rebuilt = build_model(
                    loaded["model_type"],
                    tuple(loaded["feature_names"]),
                    loaded["stats"],
                    loaded["model_kwargs"],
                )
                rebuilt.load_state_dict(loaded["model"])
                rebuilt.eval()
                with torch.inference_mode():
                    self.assertTrue(
                        torch.allclose(model.predict_mean(raw), rebuilt.predict_mean(raw))
                    )


class Branch3LossAndHeadTests(unittest.TestCase):
    def test_linear_5flag_and_all_heads_finite_grads_and_roundtrip(self):
        x, y = Branch1ModelTests()._synthetic_batch()
        y[0, 0] = 0.0
        y[1, 1] = 1.0
        y[2, 0] = 200.0
        stats = fit_feature_stats(x, y, FEATURES)
        raw = torch.tensor(x)
        targets = torch.tensor(y)

        cases = (
            ("poisson", poisson_loss_fn),
            ("nb", nb_loss_fn),
            ("zinb", zinb_loss_fn),
            ("direct_count", l1_loss_fn),
            ("direct_count", lambda m, rx, ry: smooth_l1_loss_fn(m, rx, ry, beta=0.5)),
        )
        for head_type, loss_fn in cases:
            kwargs = {
                "arch": "dcn_resnet",
                "width": 32,
                "num_blocks": 2,
                "dropout": 0.0,
                "calendar_mode": "linear_5flag",
                "month_harmonics": 1,
                "head_type": head_type,
            }
            model = build_model("datesafe_twotower", FEATURES, stats, kwargs)
            self.assertEqual(model.frontend.slot_flags_dim, 26)
            self.assertEqual(tuple(model.calendar_tower.weight.shape), (2, 5))
            if head_type == "direct_count":
                model.eval()
                with torch.inference_mode():
                    self.assertTrue(
                        torch.allclose(
                            model.predict_mean(raw), model.frontend.compute_anchor(raw), atol=1e-5
                        )
                    )
            model.train()
            loss = loss_fn(model, raw, targets)
            self.assertTrue(torch.isfinite(loss), msg=f"non-finite loss for {head_type}")
            loss.backward()
            for name, param in model.named_parameters():
                if param.grad is not None:
                    self.assertTrue(
                        torch.isfinite(param.grad).all(), msg=f"non-finite grad in {name}"
                    )

            model.eval()
            with tempfile.TemporaryDirectory() as folder:
                ckpt_path = Path(folder) / "model.pt"
                torch.save(
                    {
                        "model": model.state_dict(),
                        "model_type": "datesafe_twotower",
                        "feature_names": FEATURES,
                        "stats": stats,
                        "model_kwargs": kwargs,
                    },
                    ckpt_path,
                )
                loaded = torch.load(ckpt_path, map_location="cpu", weights_only=True)
                rebuilt = build_model(
                    loaded["model_type"],
                    tuple(loaded["feature_names"]),
                    loaded["stats"],
                    loaded["model_kwargs"],
                )
                rebuilt.load_state_dict(loaded["model"])
                rebuilt.eval()
                with torch.inference_mode():
                    pred = rebuilt.predict_mean(raw)
                    self.assertTrue((pred >= 0).all())
                    self.assertTrue(torch.allclose(model.predict_mean(raw), pred))


if __name__ == "__main__":
    unittest.main()
