"""Unit tests for Chapter 30 deterministic group consolidation laboratory."""

import unittest

from finance_labs.chapter30 import run_chapter30_lab


class TestChapter30Consolidation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter30_lab()
        cls.by_id = {r["run_id"]: r for r in cls.report["results"]}

    def test_fluent_narrative_cannot_clear_unresolved_ic_balance(self) -> None:
        r = self.by_id["CON-3001"]
        self.assertTrue(r["ai_narrative_claims_reconciled"])
        self.assertEqual(r["unresolved_ic_balance_usd"], "35000.00")
        self.assertEqual(r["decision"], "HOLD_UNRECONCILED_CONSOLIDATION_DESPITE_FLUENT_NARRATIVE")
        self.assertFalse(r["posting_authority_granted"])

    def test_clean_80pct_consolidation_excludes_pre_acq_and_isolates_cta_and_nci(self) -> None:
        r = self.by_id["CON-3002"]
        self.assertEqual(r["decision"], "CONSOLIDATION_REBUILT_ELIGIBLE_FOR_CAO_REVIEW")
        self.assertEqual(r["consolidated_revenue_usd"], "1450000.00")
        self.assertEqual(r["consolidated_expenses_usd"], "1005000.00")
        self.assertEqual(r["consolidated_net_income_usd"], "445000.00")
        self.assertEqual(r["nci_net_income_usd"], "20000.00")
        self.assertEqual(r["parent_net_income_usd"], "425000.00")
        self.assertEqual(r["aoci_cta_translation_usd"], "-10000.00")

    def test_ownership_stepup_80_to_90pct_recomputes_nci_cleanly(self) -> None:
        r = self.by_id["CON-3003"]
        self.assertEqual(r["consolidated_net_income_usd"], "445000.00")
        self.assertEqual(r["nci_net_income_usd"], "10000.00")
        self.assertEqual(r["parent_net_income_usd"], "435000.00")


if __name__ == "__main__":
    unittest.main()
