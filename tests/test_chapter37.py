"""Unit tests for Chapter 37 unified forecast cadence and override governance lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter37 import run_chapter37_lab


class TestChapter37ForecastCadence(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter37_lab(out_path=None)
        cls.by_id = {r["design_id"]: r for r in cls.report["results"]}

    def test_cad3701_parallel_shadow_cycle_increases_latency_and_blocks(self) -> None:
        r = self.by_id["CAD-3701"]
        self.assertEqual(r["decision"], "BLOCKED_UNOWNED_PARALLEL_FORECAST_CYCLE")
        self.assertEqual(r["total_decision_latency_days"], "18.50")
        self.assertEqual(r["latency_delta_vs_baseline_days"], "4.50")
        self.assertEqual(r["effort_delta_vs_baseline_hours"], "38.00")

    def test_cad3702_unlogged_override_blocked(self) -> None:
        r = self.by_id["CAD-3702"]
        self.assertEqual(r["decision"], "BLOCKED_UNAUDITED_FORECAST_OVERRIDE")
        self.assertEqual(r["unlogged_override_count"], 1)

    def test_cad3703_horizon_mismatch_blocked(self) -> None:
        r = self.by_id["CAD-3703"]
        self.assertEqual(r["decision"], "BLOCKED_PLANNING_HORIZON_MISMATCH")

    def test_cad3704_unified_cadence_cuts_latency_and_approves(self) -> None:
        r = self.by_id["CAD-3704"]
        self.assertEqual(r["decision"], "APPROVED_UNIFIED_FORECAST_CADENCE")
        self.assertEqual(r["total_decision_latency_days"], "7.50")
        self.assertEqual(r["latency_delta_vs_baseline_days"], "-6.50")
        self.assertEqual(r["effort_delta_vs_baseline_hours"], "-42.00")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
