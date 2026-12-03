"""Unit tests for Chapter 27 item-level reconciliation discipline lab."""

import unittest

from finance_labs.chapter27 import run_chapter27_lab


class TestChapter27Reconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter27_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_clean_reconciliation_with_verified_timing(self) -> None:
        r = self.by_id["RCN-2701"]
        self.assertEqual(r["decision"], "RECONCILED_CLEAN_WITH_VERIFIED_TIMING")
        self.assertEqual(r["gross_unmatched_abs_usd"], "0.00")
        self.assertFalse(r["posting_authority_granted"])

    def test_zero_net_variance_hiding_offsetting_errors_fails(self) -> None:
        r = self.by_id["RCN-2702"]
        self.assertEqual(r["net_variance_usd"], "0.00")
        self.assertEqual(r["gross_unmatched_abs_usd"], "95000.00")
        self.assertEqual(r["decision"], "FAILED_OFFSETTING_ERRORS_CONCEALED_BY_ZERO_NET")

    def test_stale_74day_timing_item_fails(self) -> None:
        r = self.by_id["RCN-2703"]
        self.assertEqual(r["decision"], "FAILED_STALE_AGED_RECONCILING_ITEM")
        self.assertEqual(r["gross_unmatched_abs_usd"], "18500.00")

    def test_circular_non_independent_sources_blocked(self) -> None:
        r = self.by_id["RCN-2704"]
        self.assertEqual(r["decision"], "BLOCKED_NON_INDEPENDENT_CIRCULAR_SOURCES")

    def test_open_items_remain_visible_at_gross_value(self) -> None:
        r = self.by_id["RCN-2705"]
        self.assertEqual(r["decision"], "UNRECONCILED_OPEN_ITEMS_VISIBLE")
        self.assertEqual(r["gross_unmatched_abs_usd"], "31000.00")
        self.assertEqual(r["unmatched_item_count"], 2)


if __name__ == "__main__":
    unittest.main()
