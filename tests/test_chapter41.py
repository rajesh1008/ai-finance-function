"""Unit tests for Chapter 41 scenarios, stress testing, and decision trigger lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter41 import run_chapter41_lab


class TestChapter41ScenariosStress(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter41_lab(out_path=None)
        cls.by_id = {r["scenario_id"]: r for r in cls.report["results"]}

    def test_scn4101_impossible_uncorrelated_scenario_blocked(self) -> None:
        self.assertEqual(
            self.by_id["SCN-4101"]["decision"],
            "BLOCKED_ECONOMICALLY_INFEASIBLE_SCENARIO",
        )

    def test_scn4102_mislabeled_probability_scenario_blocked(self) -> None:
        self.assertEqual(
            self.by_id["SCN-4102"]["decision"],
            "BLOCKED_SCENARIO_MISLABELED_AS_PROBABILITY",
        )

    def test_scn4103_joint_stress_breaches_trigger_and_activates_capex_deferral(self) -> None:
        r = self.by_id["SCN-4103"]
        self.assertEqual(r["decision"], "STRESS_TRIGGER_ACTIVATED_MITIGATION_READY")
        self.assertEqual(r["ending_cash_musd"], "43.00")
        self.assertEqual(r["available_revolver_musd"], "15.00")
        self.assertEqual(r["pre_mitigation_total_liquidity_musd"], "58.00")
        self.assertEqual(r["liquidity_shortfall_musd"], "2.00")
        self.assertEqual(r["post_mitigation_total_liquidity_musd"], "70.00")
        self.assertEqual(r["trigger_action_id"], "TRG-CAPEX-DEFER-01")

    def test_scn4104_clean_base_scenario_approved(self) -> None:
        r = self.by_id["SCN-4104"]
        self.assertEqual(r["decision"], "APPROVED_CONDITIONAL_SCENARIO_PLAN")
        self.assertEqual(r["ending_cash_musd"], "71.00")
        self.assertEqual(r["pre_mitigation_total_liquidity_musd"], "101.00")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
