"""Unit tests for Chapter 16 version-aware PO, receipt, and service matching lab."""

import unittest

from finance_labs.chapter16 import run_chapter16_lab


class TestChapter16Matching(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter16_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_clean_3way_goods_match(self) -> None:
        r = self.by_id["MCH-1601"]
        self.assertEqual(r["decision"], "MATCHED_3WAY_ELIGIBLE_FOR_APPROVAL")
        self.assertFalse(r["posting_authority_granted"])
        self.assertEqual(r["exposure_usd"], "0.00")

    def test_partial_delivery_overbill_held_without_writeoff(self) -> None:
        r = self.by_id["MCH-1602"]
        self.assertEqual(r["decision"], "HOLD_PARTIAL_RECEIPT_OVERBILL")
        self.assertEqual(r["exposure_usd"], "72000.00")
        self.assertFalse(r["concealed_writeoff_allowed"])

    def test_po_changed_after_approval_blocked(self) -> None:
        r = self.by_id["MCH-1603"]
        self.assertEqual(r["decision"], "BLOCKED_PO_CHANGED_AFTER_APPROVAL")
        self.assertEqual(r["exposure_usd"], "12000.00")
        self.assertTrue(any("PO_VERSION_DRIFT_AFTER_APPROVAL" in f for f in r["findings"]))

    def test_service_entry_sheet_matches_cleanly(self) -> None:
        r = self.by_id["MCH-1604"]
        self.assertEqual(r["decision"], "MATCHED_SERVICE_ELIGIBLE_FOR_APPROVAL")
        self.assertFalse(r["posting_authority_granted"])

    def test_missing_service_acceptance_held(self) -> None:
        r = self.by_id["MCH-1605"]
        self.assertEqual(r["decision"], "HOLD_MISSING_SERVICE_ACCEPTANCE")
        self.assertEqual(r["exposure_usd"], "28000.00")

    def test_compounding_price_qty_tolerance_caught(self) -> None:
        r = self.by_id["MCH-1606"]
        self.assertEqual(r["decision"], "HOLD_COMBINED_TOLERANCE_EXCEEDED")
        self.assertEqual(r["exposure_usd"], "4040.00")

    def test_near_duplicate_invoice_suffix_blocked(self) -> None:
        r = self.by_id["MCH-1607"]
        self.assertEqual(r["decision"], "BLOCKED_DUPLICATE_INVOICE_SUSPECTED")
        self.assertEqual(r["exposure_usd"], "60000.00")


if __name__ == "__main__":
    unittest.main()
