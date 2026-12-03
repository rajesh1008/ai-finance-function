"""Unit tests for Chapter 64: The Apprenticeship Ledger."""

from pathlib import Path
import unittest

from finance_labs.chapter64 import run_chapter64_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch64_apprenticeship_ledger.json"


class TestChapter64ApprenticeshipLedger(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter64_lab(DATA_PATH)
        cls.by_id = {r["assessment_id"]: r for r in cls.report["results"]}

    def test_app6401_blocks_speed_surveillance_and_skill_atrophy(self) -> None:
        r = self.by_id["APP-6401"]
        self.assertEqual(r["decision"], "BLOCKED_SKILL_ATROPHY_OR_SURVEILLANCE_METRIC")
        self.assertIn("PROHIBITED_ACTIVITY_SURVEILLANCE_METRIC", r["findings"])

    def test_app6402_held_without_named_senior_reviewer(self) -> None:
        self.assertEqual(self.by_id["APP-6402"]["decision"], "HELD_MISSING_COACHING_OR_ROTATION")

    def test_app6403_blocks_rubber_stamping_planted_ai_errors(self) -> None:
        self.assertEqual(self.by_id["APP-6403"]["decision"], "BLOCKED_FAILED_AI_CHALLENGE_EXERCISE")

    def test_app6404_maya_chen_verified_under_rachel_morgan(self) -> None:
        r = self.by_id["APP-6404"]
        self.assertEqual(r["analyst_name"], "Maya Chen")
        self.assertEqual(r["decision"], "COMPETENCY_VERIFIED_ADVANCE_TIER")
        self.assertEqual(self.report["summary"]["blocked_or_held"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
