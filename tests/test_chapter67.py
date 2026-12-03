"""Unit tests for Chapter 67: The Small Finance Team."""

from pathlib import Path
import unittest

from finance_labs.chapter67 import run_chapter67_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch67_small_finance_team.json"


class TestChapter67SmallFinanceTeam(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter67_lab(DATA_PATH)
        cls.by_id = {r["setup_id"]: r for r in cls.report["results"]}

    def test_sml6701_blocks_unmaintainable_enterprise_agent_platform(self) -> None:
        self.assertEqual(self.by_id["SML-6701"]["decision"], "BLOCKED_UNMAINTAINABLE_ENTERPRISE_OVERBUILD")

    def test_sml6702_blocks_erased_compensating_review(self) -> None:
        self.assertEqual(self.by_id["SML-6702"]["decision"], "BLOCKED_MISSING_COMPENSATING_CONTROL")

    def test_sml6703_blocks_missing_evidence_and_weekly_recon(self) -> None:
        self.assertEqual(self.by_id["SML-6703"]["decision"], "BLOCKED_EVIDENCE_OR_RECONCILIATION_GAP")

    def test_sml6704_approves_minimum_viable_controlled_operation(self) -> None:
        self.assertEqual(self.by_id["SML-6704"]["decision"], "APPROVED_MINIMUM_VIABLE_CONTROLLED_OPERATION")
        self.assertEqual(self.report["summary"]["blocked_setups"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
