"""Unit tests for Chapter 29 intercompany counterparty matrix laboratory."""

import unittest

from finance_labs.chapter29 import run_chapter29_lab


class TestChapter29Intercompany(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter29_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_clean_reciprocal_pair_ready_for_elimination_proposal(self) -> None:
        r = self.by_id["IC-2901"]
        self.assertEqual(r["decision"], "ELIMINATION_PROPOSAL_READY")
        self.assertEqual(r["elimination_proposed_usd"], "150000.00")
        self.assertEqual(r["group_plug_used_usd"], "0.00")

    def test_unilateral_balance_blocked_without_group_plug(self) -> None:
        r = self.by_id["IC-2902"]
        self.assertEqual(r["decision"], "BLOCKED_NO_RECIPROCAL_ENTRY_NO_GROUP_PLUG")
        self.assertEqual(r["unmatched_exposure_usd"], "88000.00")
        self.assertEqual(r["group_plug_used_usd"], "0.00")

    def test_period_and_currency_mismatch_held_for_local_acceptance(self) -> None:
        r = self.by_id["IC-2903"]
        self.assertEqual(r["decision"], "HOLD_PERIOD_AND_CURRENCY_MISMATCH_LOCAL_ACCEPTANCE_REQUIRED")
        self.assertTrue(r["local_acceptance_required"])

    def test_fx_rate_disagreement_held_for_revaluation(self) -> None:
        r = self.by_id["IC-2904"]
        self.assertEqual(r["decision"], "HOLD_FX_RATE_DISAGREEMENT_REVALUE_BEFORE_ELIMINATION")
        self.assertEqual(r["unmatched_exposure_usd"], "1500.00")

    def test_transfer_pricing_dispute_held_for_tax_and_local_signoff(self) -> None:
        r = self.by_id["IC-2905"]
        self.assertEqual(r["decision"], "HOLD_TRANSFER_PRICING_DISPUTE_TAX_AND_LOCAL_SIGNOFF")
        self.assertEqual(r["unmatched_exposure_usd"], "18000.00")


if __name__ == "__main__":
    unittest.main()
