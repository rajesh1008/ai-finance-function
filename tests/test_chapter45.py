"""Unit tests for Chapter 45 cash visibility and liquidity forecasting lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter45 import run_chapter45_lab


class TestChapter45CashVisibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter45_lab(out_path=None)
        cls.by_id = {r["snapshot_id"]: r for r in cls.report["results"]}

    def test_csh4501_restricted_cash_commingled_blocked(self) -> None:
        r = self.by_id["CSH-4501"]
        self.assertEqual(r["decision"], "BLOCKED_RESTRICTED_CASH_COMMINGLED")
        self.assertEqual(r["true_unrestricted_cash_musd"], "18.00")
        self.assertEqual(r["restricted_cash_musd"], "14.00")
        self.assertEqual(r["funding_draw_needed_musd"], "7.00")

    def test_csh4502_stale_bank_feed_escalated_and_blocked(self) -> None:
        r = self.by_id["CSH-4502"]
        self.assertEqual(r["decision"], "BLOCKED_STALE_BANK_FEED_ESCALATED")
        self.assertEqual(r["stale_accounts"], ["ACCT-OH-02(29.5h)"])

    def test_csh4503_unreconciled_forecast_gap_blocked(self) -> None:
        self.assertEqual(self.by_id["CSH-4503"]["decision"], "BLOCKED_UNRECONCILED_CASH_FORECAST")

    def test_csh4504_clean_fresh_position_surfaces_7m_draw(self) -> None:
        r = self.by_id["CSH-4504"]
        self.assertEqual(r["decision"], "APPROVED_QUALIFIED_LIQUIDITY_BRIEF")
        self.assertEqual(r["funding_draw_needed_musd"], "7.00")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
