"""Unit tests for Chapter 49 fail-closed finance model gateway."""

from __future__ import annotations

import unittest

from finance_labs.chapter49 import run_chapter49_lab


class TestChapter49ModelGateway(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter49_lab(out_path=None)
        cls.by_id = {r["req_id"]: r for r in cls.report["results"]}

    def test_gw4901_unapproved_fallback_fails_closed(self) -> None:
        r = self.by_id["GW-4901"]
        self.assertEqual(r["decision"], "BLOCKED_FAIL_CLOSED_FALLBACK_POLICY_VIOLATION")
        self.assertIsNone(r["selected_model"])

    def test_gw4902_unpinned_rolling_alias_blocked(self) -> None:
        self.assertEqual(self.by_id["GW-4902"]["decision"], "BLOCKED_UNPINNED_MODEL_VERSION_DRIFT_RISK")

    def test_gw4903_unredacted_pii_blocked(self) -> None:
        self.assertEqual(self.by_id["GW-4903"]["decision"], "BLOCKED_UNREDACTED_SENSITIVE_PAYLOAD")

    def test_gw4904_approved_equivalent_fallback_routes_cleanly(self) -> None:
        r = self.by_id["GW-4904"]
        self.assertEqual(r["decision"], "ROUTED_APPROVED_EQUIVALENT_FALLBACK")
        self.assertEqual(r["selected_model"], "priv-fin-backup-v2.4")
        self.assertEqual(r["estimated_cost_usd"], "0.0042")

    def test_gw4905_local_pinned_model_routes_cleanly(self) -> None:
        r = self.by_id["GW-4905"]
        self.assertEqual(r["decision"], "ROUTED_APPROVED_PRIMARY_PINNED")
        self.assertEqual(r["execution_mode"], "LOCAL_OFFLINE_PINNED_MODEL")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
