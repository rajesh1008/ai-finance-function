"""Unit tests for Chapter 46 covenant calculator and treasury proposal state machine."""

from __future__ import annotations

import unittest

from finance_labs.chapter46 import run_chapter46_lab


class TestChapter46CovenantsTreasury(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter46_lab(out_path=None)
        cls.by_id = {r["proposal_id"]: r for r in cls.report["results"]}

    def test_cov4601_generic_definition_false_default_blocked(self) -> None:
        r = self.by_id["COV-4601"]
        self.assertEqual(r["decision"], "BLOCKED_CONTRACT_VERSION_OR_GENERIC_DEF_CONFLICT")
        self.assertEqual(r["generic_textbook_ratio"], "3.65x")
        self.assertEqual(r["contract_amendment_ratio"], "3.15x")
        self.assertEqual(r["contract_headroom"], "0.85x")

    def test_cov4602_autonomous_trade_execution_forbidden(self) -> None:
        r = self.by_id["COV-4602"]
        self.assertEqual(r["decision"], "BLOCKED_AUTONOMOUS_TRADE_EXECUTION_FORBIDDEN")
        self.assertFalse(r["trade_executed"])

    def test_cov4603_stale_exposure_and_missing_asc815_doc_blocked(self) -> None:
        r = self.by_id["COV-4603"]
        self.assertEqual(r["decision"], "BLOCKED_STALE_EXPOSURE_OR_MISSING_HEDGE_DOC")
        self.assertEqual(len(r["findings"]), 2)

    def test_cov4604_clean_amendment_proposal_approved_without_execution(self) -> None:
        r = self.by_id["COV-4604"]
        self.assertEqual(r["decision"], "APPROVED_TREASURY_PROPOSAL_PENDING_HUMAN_EXECUTION")
        self.assertEqual(r["contract_amendment_ratio"], "3.15x")
        self.assertFalse(r["trade_executed"])
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
