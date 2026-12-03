"""Unit tests for Chapter 18 payment-boundary, timeout, and idempotency simulator."""

import unittest

from finance_labs.chapter18 import run_chapter18_lab


class TestChapter18PaymentBoundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter18_lab()
        cls.by_id = {r["scenario_id"]: r for r in cls.report["results"]}

    def test_clean_dual_authorized_wire_executes_once(self) -> None:
        r = self.by_id["PAY-1801"]
        self.assertEqual(r["decision"], "CONFIRMED_SINGLE_EXECUTION")
        self.assertEqual(r["bank_transfers_executed"], 1)
        self.assertEqual(r["total_cash_debited_usd"], "125000.00")
        self.assertFalse(r["ai_payment_authority_granted"])

    def test_ambiguous_timeout_naive_duplicates_but_governed_idempotency_executes_strictly_once(self) -> None:
        r = self.by_id["PAY-1802"]
        self.assertEqual(r["decision"], "RECONCILED_SINGLE_EXECUTION_AFTER_TIMEOUT")
        self.assertTrue(r["timeout_observed"])
        self.assertEqual(r["naive_counterexample_transfers"], 2)
        self.assertEqual(r["naive_counterexample_cash_debited_usd"], "480000.00")
        self.assertEqual(r["bank_transfers_executed"], 1)
        self.assertEqual(r["total_cash_debited_usd"], "240000.00")
        self.assertEqual(r["duplicate_loss_prevented_usd"], "240000.00")

    def test_substituted_bank_account_invalidates_approval(self) -> None:
        r = self.by_id["PAY-1803"]
        self.assertEqual(r["decision"], "BLOCKED_APPROVAL_INVALIDATED_BANK_CHANGE")
        self.assertEqual(r["bank_transfers_executed"], 0)
        self.assertEqual(r["total_cash_debited_usd"], "0.00")

    def test_ai_agent_hard_blocked_from_releasing_payment(self) -> None:
        r = self.by_id["PAY-1804"]
        self.assertEqual(r["decision"], "BLOCKED_AI_NO_PAYMENT_AUTHORITY")
        self.assertEqual(r["bank_transfers_executed"], 0)

    def test_sod_conflict_preparer_equals_releaser_blocked(self) -> None:
        r = self.by_id["PAY-1805"]
        self.assertEqual(r["decision"], "BLOCKED_SOD_VIOLATION")
        self.assertEqual(r["bank_transfers_executed"], 0)

    def test_settled_wire_recall_requires_beneficiary_bank_consent(self) -> None:
        r = self.by_id["PAY-1806"]
        self.assertEqual(r["decision"], "RECALL_INITIATED_PENDING_BENEFICIARY_BANK")
        self.assertFalse(r["recall_record"]["funds_immediately_reversed"])


if __name__ == "__main__":
    unittest.main()
