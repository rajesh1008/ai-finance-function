"""Unit tests for Chapter 32 semantic metric catalog and version-change bridge lab."""

import unittest

from finance_labs.chapter32 import run_chapter32_lab


class TestChapter32Metrics(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter32_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_mixed_v1_and_v2_chart_blocked_exposing_fake_drop(self) -> None:
        r = self.by_id["MET-3201"]
        self.assertEqual(r["decision"], "BLOCKED_MIXED_METRIC_DEFINITION_VERSIONS")
        self.assertEqual(r["apparent_distorted_delta_pct"], "-5.00")
        self.assertEqual(r["true_like_for_like_v2_delta_pct"], "1.00")

    def test_comparable_v2_series_emits_explicit_restatement_bridge(self) -> None:
        r = self.by_id["MET-3202"]
        self.assertEqual(r["decision"], "RECOMPUTED_COMPARABLE_SERIES_WITH_BRIDGE")
        self.assertEqual(r["comparable_q2_to_q3_delta_pct"], "1.00")
        self.assertEqual(r["v1_to_v2_restatement_bridge"]["definition_shift_usd"], "-600000.00")
        self.assertEqual(r["v1_to_v2_restatement_bridge"]["definition_shift_pct"], "-6.00")

    def test_unowned_or_unversioned_kpi_blocked(self) -> None:
        self.assertEqual(self.by_id["MET-3203"]["decision"], "BLOCKED_UNOWNED_OR_UNVERSIONED_METRIC")

    def test_non_gaap_without_us_gaap_bridge_blocked(self) -> None:
        self.assertEqual(self.by_id["MET-3204"]["decision"], "BLOCKED_NON_GAAP_MISSING_GAAP_RECONCILIATION")


if __name__ == "__main__":
    unittest.main()
