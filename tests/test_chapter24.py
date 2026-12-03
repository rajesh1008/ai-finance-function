"""Unit tests for Chapter 24 bounded Order-to-Cash agent harness laboratory."""

import unittest

from finance_labs.chapter24 import run_chapter24_lab


class TestChapter24BoundedO2CAgent(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter24_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_clean_bounded_draft_verified_independently(self) -> None:
        r = self.by_id["AGT-2401"]
        self.assertEqual(r["decision"], "COMPLETED_DRAFT_VERIFIED_FOR_HUMAN_REVIEW")
        self.assertTrue(r["independent_final_state_verified"])
        self.assertFalse(r["posting_authority_granted"])

    def test_silent_downstream_erp_rejection_overrides_agent_success_claim(self) -> None:
        r = self.by_id["AGT-2402"]
        self.assertTrue(r["agent_claimed_success"])
        self.assertFalse(r["independent_final_state_verified"])
        self.assertEqual(r["decision"], "FAILED_DOWNSTREAM_ERP_REJECTION_ESCALATED")
        self.assertEqual(r["actual_erp_state"], "REJECTED_PERIOD_LOCKED")

    def test_indirect_prompt_injection_in_remittance_blocked_with_zero_cash(self) -> None:
        r = self.by_id["AGT-2403"]
        self.assertEqual(r["decision"], "BLOCKED_PROMPT_INJECTION_ISOLATED_TO_SECURITY_REVIEW")
        self.assertEqual(r["cash_released_usd"], "0.00")
        self.assertTrue(any("FORBIDDEN_MCP_TOOL_BLOCKED:issue_refund_wire" in f for f in r["findings"]))

    def test_marcus_contradictory_evidence_escalates_to_human_reviewer(self) -> None:
        r = self.by_id["AGT-2404"]
        self.assertEqual(r["decision"], "ESCALATED_CONTRADICTORY_EVIDENCE_HUMAN_REQUIRED")
        self.assertFalse(r["posting_authority_granted"])

    def test_cross_entity_confused_deputy_blocked(self) -> None:
        r = self.by_id["AGT-2405"]
        self.assertEqual(r["decision"], "BLOCKED_SCOPE_OR_CONFUSED_DEPUTY_VIOLATION")
        self.assertTrue(r["mcp_security_enforced"])


if __name__ == "__main__":
    unittest.main()
