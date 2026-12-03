"""Unit tests for Chapter 17 exception desk, T&E, service accrual, and H2R queue lab."""

import unittest

from finance_labs.chapter17 import run_chapter17_lab


class TestChapter17ExceptionDesk(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter17_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_high_value_reclassification_clearance_blocked(self) -> None:
        r = self.by_id["EXC-1701"]
        self.assertEqual(r["priority"], "P0_CRITICAL")
        self.assertEqual(r["final_status"], "OPEN")
        self.assertEqual(r["category"], "MISSING_SERVICE_ACCEPTANCE")
        self.assertTrue(any("BLOCKED_RECLASSIFICATION_CLOSE_ATTEMPT" in f for f in r["control_flags"]))

    def test_maya_chen_supervised_junior_rotation_dual_signoff(self) -> None:
        r = self.by_id["EXC-1702"]
        self.assertEqual(r["final_status"], "RESOLVED_ACCRUAL_PREPARED")
        self.assertTrue(r["dual_signoff_verified"])
        self.assertFalse(r["posting_authority_granted"])

    def test_te_split_transaction_evasion_detected(self) -> None:
        r = self.by_id["EXC-1703"]
        self.assertEqual(r["priority"], "P1_HIGH")
        self.assertEqual(r["final_status"], "ESCALATED_POLICY_COMPLIANCE")
        self.assertTrue(any("SPLIT_EXPENSE_THRESHOLD_EVASION" in f for f in r["control_flags"]))

    def test_h2r_payroll_accrual_stub_and_unmapped_cc_escalated(self) -> None:
        r = self.by_id["EXC-1704"]
        self.assertEqual(r["priority"], "P0_CRITICAL")
        self.assertEqual(r["final_status"], "ESCALATED_H2R_PAYROLL_RECONCILIATION")
        self.assertTrue(any("H2R_STUB_VERIFIED_UNMAPPED_CC:CC-412=$86000.00" in f for f in r["control_flags"]))

    def test_reopened_exception_preserves_full_history_and_true_age(self) -> None:
        r = self.by_id["EXC-1705"]
        self.assertEqual(r["final_status"], "REOPENED_ESCALATED")
        self.assertEqual(r["reopen_count"], 1)
        self.assertEqual(r["history_length"], 3)
        self.assertEqual(r["cumulative_age_days"], 16)

    def test_transient_technical_timeout_distinguished_from_evidence_gap(self) -> None:
        r = self.by_id["EXC-1706"]
        self.assertEqual(r["priority"], "P3_LOW")
        self.assertEqual(r["final_status"], "RETRY_ELIGIBLE_TRANSIENT_TECH")


if __name__ == "__main__":
    unittest.main()
