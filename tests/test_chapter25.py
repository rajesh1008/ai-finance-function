"""Unit tests for Chapter 25 journal lifecycle and evidence-trail sandbox."""

import unittest

from finance_labs.chapter25 import run_chapter25_lab


class TestChapter25Journals(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter25_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_clean_evidenced_accrual_with_reversal_link_eligible(self) -> None:
        r = self.by_id["JRN-2501"]
        self.assertEqual(r["decision"], "ELIGIBLE_JOURNAL_PROPOSAL_FOR_HUMAN_POSTING")
        self.assertEqual(r["reversal_link_id"], "REV-2501")
        self.assertFalse(r["posting_authority_granted"])

    def test_expired_recurring_template_blocked(self) -> None:
        r = self.by_id["JRN-2502"]
        self.assertEqual(r["decision"], "BLOCKED_EXPIRED_RECURRING_TEMPLATE")

    def test_unbalanced_journal_blocked(self) -> None:
        r = self.by_id["JRN-2503"]
        self.assertEqual(r["decision"], "BLOCKED_UNBALANCED_JOURNAL")

    def test_unsupported_journal_without_workpaper_blocked(self) -> None:
        r = self.by_id["JRN-2504"]
        self.assertEqual(r["decision"], "BLOCKED_MISSING_SUPPORTING_EVIDENCE")

    def test_balanced_but_misclassified_internal_transfer_blocked(self) -> None:
        r = self.by_id["JRN-2505"]
        self.assertEqual(r["decision"], "BLOCKED_MISCLASSIFIED_ACCOUNTING_ASSERTION")

    def test_closed_period_journal_blocked(self) -> None:
        r = self.by_id["JRN-2506"]
        self.assertEqual(r["decision"], "BLOCKED_CLOSED_PERIOD_VIOLATION")

    def test_self_approved_journal_blocked(self) -> None:
        r = self.by_id["JRN-2507"]
        self.assertEqual(r["decision"], "BLOCKED_SELF_APPROVAL_SOD_VIOLATION")


if __name__ == "__main__":
    unittest.main()
