"""Unit tests for Chapter 38 driver-based planning and capacity constraint lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter38 import run_chapter38_lab


class TestChapter38DriverModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter38_lab(out_path=None)
        cls.by_id = {r["model_id"]: r for r in cls.report["results"]}

    def test_drv3801_capacity_exceeded_blocks_phantom_revenue(self) -> None:
        r = self.by_id["DRV-3801"]
        self.assertEqual(r["decision"], "BLOCKED_BINDING_CAPACITY_EXCEEDED")
        self.assertEqual(r["required_inhouse_hours"], "104000.00")
        self.assertEqual(r["phantom_revenue_usd"], "7400000.00")

    def test_drv3802_broken_margin_identity_blocked(self) -> None:
        r = self.by_id["DRV-3802"]
        self.assertEqual(r["decision"], "BLOCKED_ACCOUNTING_IDENTITY_BROKEN")
        self.assertTrue(any("gm_plug_usd=1200000.00" in f for f in r["findings"]))

    def test_drv3803_unowned_price_assumption_blocked(self) -> None:
        r = self.by_id["DRV-3803"]
        self.assertEqual(r["decision"], "BLOCKED_UNOWNED_DRIVER_ASSUMPTION")

    def test_drv3804_reconciled_driver_tree_with_subcontractor_tier_approved(self) -> None:
        r = self.by_id["DRV-3804"]
        self.assertEqual(r["decision"], "APPROVED_RECONCILED_DRIVER_FORECAST")
        self.assertEqual(r["inhouse_utilization_pct"], "97.73")
        self.assertEqual(r["computed_revenue_usd"], "44400000.00")
        self.assertEqual(r["computed_gross_margin_usd"], "15480000.00")
        self.assertEqual(r["computed_gross_margin_pct"], "34.86")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
