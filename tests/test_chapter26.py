"""Unit tests for Chapter 26 accruals, contingencies, and estimation uncertainty lab."""

import unittest

from finance_labs.chapter26 import run_chapter26_lab


class TestChapter26Estimates(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter26_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_false_precision_blocked_and_us_gaap_min_vs_ifrs_midpoint_shown(self) -> None:
        r = self.by_id["EST-2601"]
        self.assertEqual(r["decision"], "BLOCKED_FALSE_PRECISION_STAGE_US_GAAP_MIN_WITH_RANGE")
        self.assertEqual(r["us_gaap_accrual_candidate_usd"], "95000.00")
        self.assertEqual(r["ifrs_ias37_comparison_usd"], "117500.00")
        self.assertEqual(r["additional_disclosed_exposure_usd"], "45000.00")
        self.assertFalse(r["posting_authority_granted"])

    def test_reasonably_possible_contingency_disclosed_only_zero_accrual(self) -> None:
        r = self.by_id["EST-2602"]
        self.assertEqual(r["decision"], "DISCLOSE_ONLY_ZERO_ACCRUAL")
        self.assertEqual(r["us_gaap_accrual_candidate_usd"], "0.00")

    def test_evidenced_warranty_best_estimate_retains_sensitivity_spread(self) -> None:
        r = self.by_id["EST-2603"]
        self.assertEqual(r["decision"], "ACCRUAL_CANDIDATE_WITH_SENSITIVITY_REGISTER")
        self.assertEqual(r["us_gaap_accrual_candidate_usd"], "82000.00")
        self.assertEqual(r["additional_disclosed_exposure_usd"], "28000.00")

    def test_type1_subsequent_event_updates_q3_with_version_trail(self) -> None:
        r = self.by_id["EST-2604"]
        self.assertEqual(r["decision"], "UPDATE_Q3_ESTIMATE_TYPE1_SUBSEQUENT_EVENT")
        self.assertEqual(r["target_period"], "2026-09")

    def test_type2_subsequent_event_blocked_from_q3_hindsight(self) -> None:
        r = self.by_id["EST-2605"]
        self.assertEqual(r["decision"], "BLOCKED_HINDSIGHT_IN_Q3_RECORD_IN_Q4_DISCLOSE_ONLY")
        self.assertEqual(r["target_period"], "2026-10")
        self.assertEqual(r["us_gaap_accrual_candidate_usd"], "0.00")


if __name__ == "__main__":
    unittest.main()
