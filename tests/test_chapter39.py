"""Unit tests for Chapter 39 point-in-time rolling-origin backtesting lab."""

from __future__ import annotations

import unittest
from decimal import Decimal

from finance_labs.chapter39 import run_chapter39_lab


class TestChapter39RollingBacktest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter39_lab(out_path=None)
        cls.by_id = {r["exp_id"]: r for r in cls.report["results"]}

    def test_bt3901_random_split_leakage_blocked(self) -> None:
        r = self.by_id["BT-3901"]
        self.assertEqual(r["decision"], "BLOCKED_TEMPORAL_SPLIT_LEAKAGE")

    def test_bt3902_revised_vintage_leakage_blocked_and_quantified(self) -> None:
        r = self.by_id["BT-3902"]
        self.assertEqual(r["decision"], "BLOCKED_DATA_VINTAGE_LEAKAGE")
        self.assertLess(Decimal(r["leaky_metrics"]["mae_musd"]), Decimal(r["true_vintage_metrics"]["mae_musd"]))

    def test_bt3903_zero_month_breaks_mape_only_policy(self) -> None:
        r = self.by_id["BT-3903"]
        self.assertEqual(r["decision"], "BLOCKED_ZERO_UNSAFE_MAPE_METRIC")
        self.assertIsNone(r["ses_metrics"]["mape_pct"])
        self.assertTrue(r["ses_metrics"]["mape_undefined_due_to_zero"])

    def test_bt3904_clean_rolling_origin_passes_with_finite_mae_wape_mase(self) -> None:
        r = self.by_id["BT-3904"]
        self.assertEqual(r["decision"], "APPROVED_POINT_IN_TIME_ROLLING_BACKTEST")
        self.assertEqual(r["evaluated_origins"], 8)
        self.assertIsNotNone(r["ses_metrics"]["mae_musd"])
        self.assertIsNotNone(r["ses_metrics"]["wape_pct"])
        self.assertIsNotNone(r["ses_metrics"]["mase"])
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
