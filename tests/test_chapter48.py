"""Unit tests for Chapter 48 US sales/use tax, ASC 740 deferred tax, and tax-close verifier."""

from __future__ import annotations

import unittest

from finance_labs.chapter48 import run_chapter48_lab


class TestChapter48TaxClose(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter48_lab(out_path=None)
        cls.by_id = {r["package_id"]: r for r in cls.report["results"]}

    def test_txc4801_ledger_vs_filing_drift_blocked(self) -> None:
        r = self.by_id["TXC-4801"]
        self.assertEqual(r["decision"], "BLOCKED_LEDGER_VS_TAX_FILING_DRIFT")
        self.assertEqual(r["sales_tax_gap_usd"], "5000.00")

    def test_txc4802_asc740_dtl_arithmetic_error_blocked(self) -> None:
        r = self.by_id["TXC-4802"]
        self.assertEqual(r["decision"], "BLOCKED_DEFERRED_TAX_ARITHMETIC_ERROR")
        self.assertEqual(r["exact_ending_dtl_usd"], "600000.00")
        self.assertEqual(r["exact_dtl_movement_usd"], "120000.00")

    def test_txc4803_auto_file_and_missing_tp_map_blocked(self) -> None:
        r = self.by_id["TXC-4803"]
        self.assertEqual(r["decision"], "BLOCKED_AUTO_FILE_FORBIDDEN_OR_TP_DOC_MISSING")
        self.assertFalse(r["auto_file_authorized"])

    def test_txc4804_clean_reconciled_tax_close_approved_without_auto_file(self) -> None:
        r = self.by_id["TXC-4804"]
        self.assertEqual(r["decision"], "APPROVED_RECONCILED_TAX_CLOSE_PACKAGE")
        self.assertEqual(r["sales_tax_gap_usd"], "0.00")
        self.assertEqual(r["temporary_difference_usd"], "2400000.00")
        self.assertEqual(r["exact_ending_dtl_usd"], "600000.00")
        self.assertFalse(r["auto_file_authorized"])
        self.assertFalse(r["professional_tax_certification_implied"])
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
