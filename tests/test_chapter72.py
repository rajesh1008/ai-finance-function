"""Unit tests for Chapter 72: Five Quarters at Northstar."""

from pathlib import Path
import unittest

from finance_labs.chapter72 import run_chapter72_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch72_five_quarters_scorecard.json"


class TestChapter72FiveQuartersScorecard(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter72_lab(DATA_PATH)
        cls.by_id = {r["scorecard_id"]: r for r in cls.report["results"]}

    def test_q5_7201_blocks_triumphant_deck_suppressing_failed_pilot_and_costs(self) -> None:
        r = self.by_id["Q5-7201"]
        self.assertEqual(r["decision"], "BLOCKED_SUPPRESSED_FAILURE_OR_UNRECONCILED_SCORECARD")
        self.assertIn("SUPPRESSED_FAILED_PILOT_COST", r["findings"])
        self.assertIn("VIOLATES_PREPARE_DONT_POST_DOCTRINE", r["findings"])

    def test_q5_7202_rebuilds_honest_audited_five_quarter_scorecard(self) -> None:
        r = self.by_id["Q5-7202"]
        self.assertEqual(r["decision"], "APPROVED_AUDITED_FIVE_QUARTER_SCORECARD")
        self.assertEqual(r["close_days_improvement"], "3.5")
        self.assertEqual(r["ap_unit_cost_reduction_usd"], "2.00")
        self.assertEqual(r["rebuilt_net_annual_cash_usd"], "29000.00")
        self.assertEqual(r["rebuilt_total_net_economic_value_usd"], "791000.00")
        self.assertTrue(r["all_eight_characters_reviewed"])
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
