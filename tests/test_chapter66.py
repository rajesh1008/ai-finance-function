"""Unit tests for Chapter 66 (Part XI Counterexample): Change, Incentives and Adoption."""

from pathlib import Path
import unittest

from finance_labs.chapter66 import run_chapter66_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch66_change_incentives.json"


class TestChapter66ChangeIncentives(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter66_lab(DATA_PATH)
        cls.by_id = {r["design_id"]: r for r in cls.report["results"]}

    def test_chg6601_counterexample_mandatory_usage_quota_blocked(self) -> None:
        r = self.by_id["CHG-6601"]
        self.assertEqual(r["decision"], "BLOCKED_PERVERSE_USAGE_QUOTA_CORRUPTS_VERIFICATION")
        self.assertEqual(r["rubber_stamped_escapes"], 19)

    def test_chg6602_punitive_refusal_culture_blocked(self) -> None:
        r = self.by_id["CHG-6602"]
        self.assertEqual(r["decision"], "BLOCKED_PUNISHED_REFUSAL_SUPPRESSES_WORKER_VOICE")

    def test_chg6603_satisfaction_only_survey_blocked(self) -> None:
        r = self.by_id["CHG-6603"]
        self.assertEqual(r["decision"], "BLOCKED_MISSING_OUTCOME_AND_QUALITY_METRICS")

    def test_chg6604_michael_bennett_protected_refusal_model_approved(self) -> None:
        r = self.by_id["CHG-6604"]
        self.assertEqual(r["decision"], "APPROVED_INCENTIVE_ALIGNED_ADOPTION_MODEL")
        self.assertEqual(r["rubber_stamped_escapes"], 0)
        self.assertEqual(self.report["summary"]["blocked_or_held"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
