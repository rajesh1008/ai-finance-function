"""Unit tests for Chapter 40 forecast model selection and comparison card lab."""

from __future__ import annotations

import unittest
from decimal import Decimal

from finance_labs.chapter40 import run_chapter40_lab


class TestChapter40ModelSelection(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter40_lab(out_path=None)
        cls.bench = cls.report["executed_offline_benchmark"]
        cls.by_id = {r["card_id"]: r for r in cls.report["results"]}

    def test_executed_benchmark_covariate_model_beats_univariate_baselines(self) -> None:
        self.assertLess(
            Decimal(self.bench["covariate_ols_mae_musd"]),
            Decimal(self.bench["seasonal_naive_mae_musd"]),
        )
        self.assertLess(
            Decimal(self.bench["covariate_ols_mae_musd"]),
            Decimal(self.bench["additive_ets_mae_musd"]),
        )

    def test_mdl4001_external_zero_shot_benchmark_blocked(self) -> None:
        self.assertEqual(
            self.by_id["MDL-4001"]["decision"],
            "BLOCKED_EXTERNAL_BENCHMARK_NOT_LOCAL_EVIDENCE",
        )

    def test_mdl4002_unreproducible_miscalibrated_dl_blocked(self) -> None:
        self.assertEqual(
            self.by_id["MDL-4002"]["decision"],
            "BLOCKED_UNREPRODUCIBLE_OR_MISCALIBRATED",
        )

    def test_mdl4003_trivial_gain_high_cost_blocked(self) -> None:
        self.assertEqual(
            self.by_id["MDL-4003"]["decision"],
            "BLOCKED_INSUFFICIENT_DECISION_VALUE_OVER_BASELINE",
        )

    def test_mdl4004_local_covariate_winner_approved(self) -> None:
        r = self.by_id["MDL-4004"]
        self.assertEqual(r["decision"], "APPROVED_MODEL_COMPARISON_CARD")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
