"""Unit tests for Chapter 20 cash-application and conservation-of-cash laboratory."""

import unittest

from finance_labs.chapter20 import run_chapter20_lab


class TestChapter20CashApplication(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter20_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_multi_invoice_exact_remittance_matches(self) -> None:
        r = self.by_id["CSH-2001"]
        self.assertEqual(r["decision"], "PROPOSED_DETERMINISTIC_MULTI_INVOICE_MATCH")
        self.assertEqual(r["applied_cash_usd"], "185000.00")
        self.assertEqual(r["unapplied_residual_usd"], "0.00")
        self.assertTrue(r["cash_conserved"])
        self.assertFalse(r["posting_authority_granted"])

    def test_wrong_customer_high_fuzzy_score_blocked(self) -> None:
        r = self.by_id["CSH-2002"]
        self.assertEqual(r["decision"], "BLOCKED_WRONG_CUSTOMER_FUZZY_MATCH")
        self.assertEqual(r["applied_cash_usd"], "0.00")
        self.assertEqual(r["unapplied_residual_usd"], "54000.00")
        self.assertTrue(r["cash_conserved"])

    def test_ambiguous_round_sum_surfaces_both_subsets_and_holds_unapplied(self) -> None:
        r = self.by_id["CSH-2003"]
        self.assertEqual(r["decision"], "HOLD_AMBIGUOUS_MULTIPLE_SUBSETS_UNAPPLIED")
        self.assertEqual(len(r["alternative_allocations"]), 2)
        self.assertEqual(r["unapplied_residual_usd"], "100000.00")
        self.assertEqual(r["applied_cash_usd"], "0.00")

    def test_short_pay_deduction_tracked_without_silent_writeoff(self) -> None:
        r = self.by_id["CSH-2004"]
        self.assertEqual(r["decision"], "PROPOSED_PARTIAL_APPLY_WITH_DEDUCTION_DISPUTE")
        self.assertEqual(r["applied_cash_usd"], "96500.00")
        self.assertEqual(r["open_deduction_dispute_usd"], "3500.00")
        self.assertTrue(r["cash_conserved"])

    def test_duplicate_remittance_notice_blocked_without_second_bank_credit(self) -> None:
        r = self.by_id["CSH-2005"]
        self.assertEqual(r["decision"], "BLOCKED_DUPLICATE_REMITTANCE_NO_SECOND_BANK_DEPOSIT")
        self.assertEqual(r["applied_cash_usd"], "0.00")

    def test_fx_settlement_difference_separated_transparently(self) -> None:
        r = self.by_id["CSH-2006"]
        self.assertEqual(r["decision"], "PROPOSED_APPLY_WITH_REALIZED_FX_VARIANCE")
        self.assertEqual(r["applied_cash_usd"], "73200.00")
        self.assertEqual(r["realized_fx_loss_usd"], "800.00")
        self.assertTrue(r["cash_conserved"])


if __name__ == "__main__":
    unittest.main()
