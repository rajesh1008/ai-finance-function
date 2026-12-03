"""Independent arithmetic and cohort checks for the Chapter 3 teaching fixture."""

from decimal import Decimal
import json
from pathlib import Path
import unittest

from finance_labs.chapter03 import run


class BaselineFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run()

    def test_scope_and_completion_populations_remain_separate(self):
        result = self.result["fixture_arithmetic"]
        self.assertEqual(result["unique_received"], 8)
        self.assertEqual(result["eligible_received"], 6)
        self.assertEqual(result["out_of_scope_received"], 2)
        self.assertEqual(result["eligible_completed_at_cutoff"], 5)
        self.assertEqual(result["eligible_open_at_cutoff"], 1)

    def test_open_case_effort_is_not_a_completed_case_lifetime_average(self):
        result = self.result["fixture_arithmetic"]
        self.assertEqual(Decimal(result["completed_eligible_labor_minutes"]), Decimal("38.5"))
        self.assertEqual(Decimal(result["all_eligible_labor_observed_minutes"]), Decimal("41.5"))
        self.assertEqual(Decimal(result["completed_eligible_mean_labor_minutes"]), Decimal("7.7"))
        self.assertEqual(Decimal(result["observed_window_labor_per_completed_eligible_record_minutes"]), Decimal("8.3"))
        self.assertIn("not mean lifetime labor", result["warning"])

    def test_open_case_age_and_out_of_scope_duration_do_not_enter_completed_lead_time(self):
        result = self.result["fixture_arithmetic"]
        self.assertEqual(Decimal(result["completed_eligible_mean_elapsed_minutes"]), Decimal("224"))
        self.assertEqual(Decimal(result["completed_eligible_median_elapsed_minutes"]), Decimal("140"))
        self.assertIn("ages, not completed lead times", result["warning"])

    def test_review_effort_and_eligible_volume_can_remove_cash_payback(self):
        scenarios = self.result["economics_review_sensitivity"]
        self.assertEqual([s["result"]["net_cash_after_operating_cost_usd_per_month"] for s in scenarios],
                         ["16000.00", "2333.33", "-11333.33"])
        self.assertIsNone(scenarios[2]["result"]["payback_months"])
        half_scope = self.result["half_scope_scenario"]["result"]
        self.assertEqual(half_scope["net_cash_after_operating_cost_usd_per_month"], "-4500.00")
        self.assertIsNone(half_scope["payback_months"])

    def test_changed_population_mix_does_not_masquerade_as_like_for_like_improvement(self):
        result = self.result["sampling_miniature"]
        self.assertEqual(Decimal(result["baseline_population_weighted_minutes"]), Decimal("6.0"))
        self.assertEqual(Decimal(result["equal_stratum_sample_unweighted_minutes"]), Decimal("9"))
        self.assertEqual(Decimal(result["after_at_baseline_weights_minutes"]), Decimal("4.8"))
        self.assertEqual(Decimal(result["after_at_changed_mix_minutes"]), Decimal("3.9"))

    def test_fresh_execution_reproduces_recorded_results_except_execution_time(self):
        root = Path(__file__).resolve().parents[1]
        recorded = json.loads((root / "outputs" / "ch03_baseline_checks.json").read_text())
        fresh = dict(self.result)
        recorded.pop("executed_at_utc")
        fresh.pop("executed_at_utc")
        self.assertEqual(fresh, recorded)


if __name__ == "__main__":
    unittest.main()
