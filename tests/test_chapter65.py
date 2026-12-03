"""Unit tests for Chapter 65: Roles, Skills and the Language of Hiring."""

from pathlib import Path
import unittest

from finance_labs.chapter65 import run_chapter65_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch65_roles_hiring.json"


class TestChapter65RolesHiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter65_lab(DATA_PATH)
        cls.by_id = {r["record_id"]: r for r in cls.report["results"]}

    def test_rol6501_blocks_redirected_historical_vacancy_claimed_live(self) -> None:
        r = self.by_id["ROL-6501"]
        self.assertEqual(r["decision"], "BLOCKED_UNVERIFIED_VACANCY_OR_MARKET_OVERCLAIM")
        self.assertIn("INDEXED_REDIRECT_MISLABELED_AS_LIVE_VACANCY", r["findings"])

    def test_rol6502_blocks_split_control_ownership(self) -> None:
        self.assertEqual(self.by_id["ROL-6502"]["decision"], "BLOCKED_SPLIT_CONTROL_OWNERSHIP")

    def test_rol6503_blocks_snapshot_market_overextrapolation(self) -> None:
        self.assertEqual(self.by_id["ROL-6503"]["decision"], "BLOCKED_SNAPSHOT_OVEREXTRAPOLATION")

    def test_rol6504_approves_unified_gbs_coe_charter(self) -> None:
        r = self.by_id["ROL-6504"]
        self.assertEqual(r["decision"], "APPROVED_OBSERVABLE_ROLE_CHARTER")
        self.assertEqual(r["responsibility_count"], 4)
        self.assertEqual(self.report["summary"]["blocked_or_held"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
