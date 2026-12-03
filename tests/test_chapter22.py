"""Unit tests for Chapter 22 credit notes, refund caps, and revenue leakage lab."""

import unittest

from finance_labs.chapter22 import run_chapter22_lab


class TestChapter22CreditRefundLeakage(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter22_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_clean_evidenced_credit_note_eligible(self) -> None:
        r = self.by_id["CRN-2201"]
        self.assertEqual(r["decision"], "ELIGIBLE_CREDIT_NOTE_PROPOSAL")
        self.assertEqual(r["net_ar_after_action_usd"], "88000.00")
        self.assertFalse(r["posting_authority_granted"])

    def test_refund_exceeding_entitlement_blocked(self) -> None:
        r = self.by_id["CRN-2202"]
        self.assertEqual(r["decision"], "BLOCKED_REFUND_EXCEEDS_ENTITLEMENT")
        self.assertEqual(r["max_refund_entitlement_usd"], "10000.00")
        self.assertEqual(r["approved_cash_refund_usd"], "0.00")

    def test_changed_refund_beneficiary_blocked(self) -> None:
        r = self.by_id["CRN-2203"]
        self.assertEqual(r["decision"], "BLOCKED_CHANGED_BENEFICIARY_REFUND")
        self.assertEqual(r["approved_cash_refund_usd"], "0.00")

    def test_offsetting_credit_and_shortpay_dispute_yields_zero_refund(self) -> None:
        r = self.by_id["CRN-2204"]
        self.assertEqual(r["decision"], "RECONCILED_OFFSET_ZERO_CASH_REFUND")
        self.assertEqual(r["net_ar_after_action_usd"], "0.00")
        self.assertEqual(r["max_refund_entitlement_usd"], "0.00")

    def test_leakage_double_counting_eliminated(self) -> None:
        r = self.by_id["CRN-2205"]
        self.assertEqual(r["decision"], "HOLD_LEAKAGE_HYPOTHESIS_DEDUPLICATED")
        self.assertEqual(r["raw_dashboard_claim_usd"], "104000.00")
        self.assertEqual(r["deduplicated_hypothesis_usd"], "52000.00")
        self.assertEqual(r["double_counted_eliminated_usd"], "52000.00")
        self.assertEqual(r["verified_recoverable_value_usd"], "0.00")

    def test_unverified_leakage_hypothesis_not_counted_as_recoverable(self) -> None:
        r = self.by_id["CRN-2206"]
        self.assertEqual(r["decision"], "HYPOTHESIS_UNDER_INVESTIGATION_NOT_RECOVERABLE_YET")
        self.assertEqual(r["verified_recoverable_value_usd"], "0.00")


if __name__ == "__main__":
    unittest.main()
