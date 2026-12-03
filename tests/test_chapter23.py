"""Unit tests for Chapter 23 working-capital cohort & DSO/CCC decomposition lab."""

import unittest

from finance_labs.chapter23 import run_chapter23_lab


class TestChapter23WorkingCapital(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter23_lab()

    def test_dso_three_factor_decomposition_reconciles_exactly(self) -> None:
        b = self.report["dso_bridge"]
        self.assertEqual(b["q1_dso_days"], "57.20")
        self.assertEqual(b["q2_dso_days"], "47.95")
        self.assertEqual(b["total_dso_change_days"], "-9.25")
        self.assertEqual(b["customer_mix_effect_days"], "-5.40")
        self.assertEqual(b["contract_terms_effect_days"], "-2.75")
        self.assertEqual(b["genuine_collections_execution_effect_days"], "-1.10")
        self.assertTrue(b["decomposition_reconciles_exact"])

    def test_mix_and_terms_not_counted_as_ai_collections_cash(self) -> None:
        c = self.report["cash_attribution_usd"]
        self.assertEqual(c["total_dso_working_capital_shift_usd"], "22200000.00")
        self.assertEqual(c["customer_mix_shift_not_ai_usd"], "12960000.00")
        self.assertEqual(c["commercial_terms_shift_not_ai_usd"], "6600000.00")
        self.assertEqual(c["attributable_ai_collections_cash_usd"], "2640000.00")
        self.assertEqual(c["dashboard_overstatement_usd"], "19560000.00")

    def test_internal_processing_speedup_releases_zero_cash_on_fixed_due_date(self) -> None:
        c = self.report["cash_attribution_usd"]
        self.assertEqual(c["internal_matching_speedup_cash_released_usd"], "0.00")

    def test_cash_conversion_cycle_uses_exact_denominators(self) -> None:
        ccc = self.report["ccc_metrics"]
        self.assertEqual(ccc["q1"]["dio_days"], "42.00")
        self.assertEqual(ccc["q1"]["dpo_days"], "45.00")
        self.assertEqual(ccc["q1"]["ccc_days"], "54.20")
        self.assertEqual(ccc["q2"]["dio_days"], "40.00")
        self.assertEqual(ccc["q2"]["dpo_days"], "45.00")
        self.assertEqual(ccc["q2"]["ccc_days"], "42.95")
        self.assertEqual(ccc["ccc_change_days"], "-11.25")


if __name__ == "__main__":
    unittest.main()
