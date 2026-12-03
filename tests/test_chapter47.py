"""Unit tests for Chapter 47 dated multi-jurisdiction tax research resolver."""

from __future__ import annotations

import unittest

from finance_labs.chapter47 import run_chapter47_lab


class TestChapter47TaxResearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter47_lab(out_path=None)
        cls.by_id = {r["query_id"]: r for r in cls.report["results"]}

    def test_tax4701_proposed_future_rule_blocked(self) -> None:
        self.assertEqual(self.by_id["TAX-4701"]["decision"], "BLOCKED_PROPOSED_OR_FUTURE_EFFECTIVE_RULE")

    def test_tax4702_missing_jurisdiction_or_date_abstains(self) -> None:
        self.assertEqual(self.by_id["TAX-4702"]["decision"], "ABSTAIN_MISSING_JURISDICTION_OR_PERIOD")

    def test_tax4703_cross_jurisdiction_mismatch_blocked(self) -> None:
        self.assertEqual(self.by_id["TAX-4703"]["decision"], "BLOCKED_JURISDICTION_OR_SUPERSEDED_MISMATCH")

    def test_tax4704_informational_matrix_flagged_for_statutory_review(self) -> None:
        self.assertEqual(
            self.by_id["TAX-4704"]["decision"],
            "FLAGGED_INFORMATIONAL_GUIDANCE_REQUIRES_STATUTORY_REVIEW",
        )

    def test_tax4705_enacted_primary_authority_approved_pending_specialist(self) -> None:
        r = self.by_id["TAX-4705"]
        self.assertEqual(r["decision"], "APPROVED_DATED_TAX_RESEARCH_MEMO_PENDING_SPECIALIST")
        self.assertFalse(r["auto_file_authorized"])
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
