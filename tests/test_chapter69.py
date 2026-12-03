"""Unit tests for Chapter 69: Public Finance and Nonprofits."""

from pathlib import Path
import unittest

from finance_labs.chapter69 import run_chapter69_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch69_public_nonprofit.json"


class TestChapter69PublicNonprofit(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter69_lab(DATA_PATH)
        cls.by_id = {r["allocation_id"]: r for r in cls.report["results"]}

    def test_npf6901_blocks_sweeping_restricted_scholarship_fund_into_operating(self) -> None:
        self.assertEqual(self.by_id["NPF-6901"]["decision"], "BLOCKED_FUND_RESTRICTION_VIOLATION")

    def test_npf6902_blocks_unappropriated_municipal_expenditure(self) -> None:
        self.assertEqual(self.by_id["NPF-6902"]["decision"], "BLOCKED_UNAPPROPRIATED_PUBLIC_EXPENDITURE")

    def test_npf6903_blocks_corporate_cost_cut_omitting_service_outcome(self) -> None:
        self.assertEqual(self.by_id["NPF-6903"]["decision"], "BLOCKED_MISSING_SERVICE_OUTCOME_METRIC")

    def test_npf6904_approves_compliant_restricted_grant_disbursement(self) -> None:
        self.assertEqual(self.by_id["NPF-6904"]["decision"], "APPROVED_RESTRICTED_FUND_DISBURSEMENT_ELIGIBLE")
        self.assertEqual(self.report["summary"]["blocked_allocations"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
