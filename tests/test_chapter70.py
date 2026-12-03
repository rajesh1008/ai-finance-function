"""Unit tests for Chapter 70: The Failed Pilot and Its Correction."""

from pathlib import Path
import unittest

from finance_labs.chapter70 import run_chapter70_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch70_failed_pilot_correction.json"


class TestChapter70FailedPilotCorrection(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter70_lab(DATA_PATH)
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_cor7001_blocks_prompt_only_overfit_without_unseen_holdout(self) -> None:
        self.assertEqual(self.by_id["COR-7001"]["decision"], "BLOCKED_PROMPT_OVERFIT_NO_UNSEEN_HOLDOUT")

    def test_cor7002_blocks_sunk_cost_continuation(self) -> None:
        self.assertEqual(self.by_id["COR-7002"]["decision"], "BLOCKED_SUNK_COST_CONTINUATION_STOP_PILOT")

    def test_cor7003_approves_disciplined_scope_reduction(self) -> None:
        self.assertEqual(self.by_id["COR-7003"]["decision"], "APPROVED_DISCIPLINED_SCOPE_REDUCTION")

    def test_cor7004_approves_root_cause_fix_with_200_unseen_holdout(self) -> None:
        self.assertEqual(self.by_id["COR-7004"]["decision"], "APPROVED_ROOT_CAUSE_FIX_REENTER_SHADOW")
        self.assertEqual(self.report["summary"]["blocked_paths"], 2)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
