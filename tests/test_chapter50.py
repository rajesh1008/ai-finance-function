"""Unit tests for Chapter 50 context, memory, MCP/A2A tool scope, and budget lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter50 import run_chapter50_lab


class TestChapter50ContextMemoryTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter50_lab(out_path=None)
        cls.by_id = {r["trace_id"]: r for r in cls.report["results"]}

    def test_ctx5001_stale_memory_override_blocked(self) -> None:
        r = self.by_id["CTX-5001"]
        self.assertEqual(r["decision"], "BLOCKED_STALE_MEMORY_CANNOT_OVERRIDE_POLICY")
        self.assertEqual(r["required_approval_tier"], "DUAL_EXECUTIVE_APPROVAL")

    def test_ctx5002_mcp_tool_escalation_blocked(self) -> None:
        self.assertEqual(self.by_id["CTX-5002"]["decision"], "BLOCKED_MCP_TOOL_SCOPE_ESCALATION")

    def test_ctx5003_a2a_token_passthrough_and_budget_blocked(self) -> None:
        r = self.by_id["CTX-5003"]
        self.assertEqual(r["decision"], "BLOCKED_A2A_TOKEN_PASSTHROUGH_OR_BUDGET_EXCEEDED")
        self.assertEqual(len(r["findings"]), 3)

    def test_ctx5004_cross_entity_memory_bleed_blocked(self) -> None:
        self.assertEqual(self.by_id["CTX-5004"]["decision"], "BLOCKED_CROSS_ENTITY_MEMORY_ISOLATION_BREACH")

    def test_ctx5005_clean_bounded_trace_approved(self) -> None:
        r = self.by_id["CTX-5005"]
        self.assertEqual(r["decision"], "APPROVED_BOUNDED_CONTEXT_AND_TOOL_TRACE")
        self.assertEqual(r["required_approval_tier"], "DUAL_EXECUTIVE_APPROVAL")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
