"""Unit tests for Chapter 43 costing, pricing, and capacity opportunity-cost lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter43 import run_chapter43_lab


class TestChapter43CostingPricing(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter43_lab(out_path=None)
        cls.by_id = {r["proposal_id"]: r for r in cls.report["results"]}

    def test_cst4301_fixed_overhead_confusion_blocked(self) -> None:
        r = self.by_id["CST-4301"]
        self.assertEqual(r["decision"], "BLOCKED_FIXED_OVERHEAD_CONFUSED_WITH_AVOIDABLE_COST")
        self.assertEqual(r["avoidable_unit_cost_usd"], "72000.00")
        self.assertEqual(r["full_absorption_unit_cost_usd"], "90000.00")
        self.assertEqual(r["net_incremental_cash_usd"], "500000.00")

    def test_cst4302_below_avoidable_floor_blocked(self) -> None:
        r = self.by_id["CST-4302"]
        self.assertEqual(r["decision"], "BLOCKED_BELOW_AVOIDABLE_CASH_FLOOR")
        self.assertEqual(r["net_incremental_cash_usd"], "-150000.00")

    def test_cst4303_capacity_opportunity_cost_blocked(self) -> None:
        r = self.by_id["CST-4303"]
        self.assertEqual(r["decision"], "BLOCKED_IGNORES_BINDING_CAPACITY_OPPORTUNITY_COST")
        self.assertEqual(r["opportunity_cost_usd"], "1150000.00")
        self.assertEqual(r["net_incremental_cash_usd"], "-650000.00")

    def test_cst4304_clean_pricing_memo_approved(self) -> None:
        r = self.by_id["CST-4304"]
        self.assertEqual(r["decision"], "APPROVED_DECISION_APPROPRIATE_PRICING_MEMO")
        self.assertEqual(r["net_incremental_cash_usd"], "500000.00")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
