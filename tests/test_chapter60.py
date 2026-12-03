"""Unit tests for Chapter 60 (Part X Counterexample): The Economics of a Verified Outcome."""

from pathlib import Path
import unittest

from finance_labs.chapter60 import run_chapter60_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch60_verified_outcome_economics.json"


class TestChapter60VerifiedOutcomeEconomics(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter60_lab(DATA_PATH)
        cls.by_id = {r["scenario_id"]: r for r in cls.report["results"]}

    def test_eco6001_reference_baseline_matches_exact_monthly_cost(self) -> None:
        r = self.by_id["ECO-6001"]
        self.assertEqual(r["decision"], "REFERENCE_BASELINE_BENCHMARK")
        self.assertEqual(r["all_in_cost_per_accepted_usd"], "4.80")
        self.assertEqual(r["monthly_total_cost_usd"], "196800.00")

    def test_eco6002_counterexample_cheaper_tokens_worsen_unit_cost(self) -> None:
        r = self.by_id["ECO-6002"]
        self.assertEqual(r["measured_token_and_infra_per_inv_usd"], "0.04")
        self.assertEqual(r["all_in_cost_per_accepted_usd"], "6.41")
        self.assertEqual(r["decision"], "BLOCKED_NEGATIVE_VERIFIED_OUTCOME_ECONOMICS")
        self.assertTrue(r["monthly_net_value_vs_baseline_usd"].startswith("-"))

    def test_eco6003_incomplete_vendor_pitch_blocked(self) -> None:
        r = self.by_id["ECO-6003"]
        self.assertEqual(r["decision"], "BLOCKED_OMITTED_ALLIN_COSTS_OR_UNVERIFIED_CASH_CLAIM")
        self.assertIn("OMITTED_SUPERVISION_REWORK_EVAL_OR_EXIT_COSTS", r["findings"])
        self.assertIn("UNVERIFIED_CASH_HEADCOUNT_REDUCTION_CLAIM", r["findings"])

    def test_eco6004_verified_outcome_separates_cash_and_capacity_and_survives_stress(self) -> None:
        r = self.by_id["ECO-6004"]
        self.assertEqual(r["decision"], "APPROVED_VERIFIED_OUTCOME_BUSINESS_CASE")
        self.assertEqual(r["all_in_cost_per_accepted_usd"], "2.80")
        self.assertEqual(r["monthly_net_value_vs_baseline_usd"], "82000.00")
        self.assertEqual(r["verified_cash_savings_monthly_usd"], "18500.00")
        self.assertEqual(r["redeployed_capacity_monthly_usd"], "63500.00")
        self.assertEqual(self.report["summary"]["blocked_business_cases"], 2)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
