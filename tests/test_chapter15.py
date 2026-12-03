"""Unit tests for Chapter 15 exact-Decimal reconciliation laboratory."""

import unittest

from finance_labs.chapter15 import parse_finite_decimal, run_chapter15_lab


class TestChapter15Reconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter15_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_clean_multiline_reconciles_without_posting_authority(self) -> None:
        r = self.by_id["REC-1501"]
        self.assertEqual(r["decision"], "RECONCILED_ELIGIBLE_FOR_MATCH")
        self.assertFalse(r["posting_authority_granted"])
        self.assertEqual(r["computed"]["recomputed_total_under_policy"], "44012.50")

    def test_internally_consistent_model_rewrite_blocked_against_source(self) -> None:
        r = self.by_id["REC-1502"]
        self.assertTrue(r["model_internally_consistent"])
        self.assertEqual(r["decision"], "BLOCKED_SOURCE_TOTAL_DISAGREEMENT")
        self.assertTrue(any("SOURCE_TOTAL_DISAGREEMENT" in f for f in r["findings"]))

    def test_omitted_page2_line_blocked(self) -> None:
        r = self.by_id["REC-1503"]
        self.assertEqual(r["decision"], "BLOCKED_OMITTED_OR_MISMATCHED_LINES")
        self.assertEqual(r["computed"]["recomputed_net_subtotal"], "92400.00")
        self.assertEqual(r["computed"]["source_printed_subtotal"], "100000.00")

    def test_decimal_shift_10x_blocked(self) -> None:
        r = self.by_id["REC-1504"]
        self.assertEqual(r["decision"], "BLOCKED_LINE_EXTENSION_DECIMAL_SHIFT")
        self.assertTrue(any("DECIMAL_SHIFT_10X" in f for f in r["findings"]))

    def test_duplicate_tax_blocked(self) -> None:
        r = self.by_id["REC-1505"]
        self.assertEqual(r["decision"], "BLOCKED_DUPLICATE_TAX")
        self.assertTrue(any("DUPLICATE_TAX_APPLIED" in f for f in r["findings"]))

    def test_non_finite_nan_and_binary_float_rejected(self) -> None:
        r = self.by_id["REC-1506"]
        self.assertEqual(r["decision"], "BLOCKED_NON_FINITE_NUMERIC")
        with self.assertRaises(ValueError):
            parse_finite_decimal(0.1, "binary_float")
        with self.assertRaises(ValueError):
            parse_finite_decimal("Infinity", "inf_test")

    def test_documented_line_vs_header_rounding_variance_accepted_explicitly(self) -> None:
        r = self.by_id["REC-1507"]
        self.assertEqual(r["decision"], "RECONCILED_WITH_DOCUMENTED_ROUNDING_POLICY")
        self.assertEqual(r["computed"]["line_level_tax"], "7.26")
        self.assertEqual(r["computed"]["header_level_tax"], "7.25")
        self.assertEqual(r["computed"]["rounding_level_delta_line_minus_header"], "0.01")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
