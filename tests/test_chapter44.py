"""Unit tests for Chapter 44 capital allocation and double-counted benefit lab."""

from __future__ import annotations

import unittest
from decimal import Decimal

from finance_labs.chapter44 import run_chapter44_lab


class TestChapter44CapitalAllocation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter44_lab(out_path=None)
        cls.by_id = {r["project_id"]: r for r in cls.report["results"]}

    def test_cap4401_double_counted_capacity_flips_npv_and_blocks(self) -> None:
        r = self.by_id["CAP-4401"]
        self.assertEqual(r["decision"], "BLOCKED_DOUBLE_COUNTED_CAPACITY_BENEFIT")
        self.assertGreater(Decimal(r["claimed_npv_usd"]), Decimal("0"))
        self.assertLess(Decimal(r["true_incremental_npv_usd"]), Decimal("0"))

    def test_cap4402_sunk_cost_blocked(self) -> None:
        self.assertEqual(self.by_id["CAP-4402"]["decision"], "BLOCKED_SUNK_COST_INCLUDED")

    def test_cap4403_negative_npv_at_60pct_adoption_blocked(self) -> None:
        r = self.by_id["CAP-4403"]
        self.assertEqual(r["decision"], "BLOCKED_NEGATIVE_NPV_OR_UNOWNED_BENEFIT")
        self.assertLess(Decimal(r["true_incremental_npv_usd"]), Decimal("0"))

    def test_cap4404_clean_incremental_capex_approved(self) -> None:
        r = self.by_id["CAP-4404"]
        self.assertEqual(r["decision"], "APPROVED_INVESTMENT_COMMITTEE_PACK")
        self.assertGreater(Decimal(r["true_incremental_npv_usd"]), Decimal("0"))
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
