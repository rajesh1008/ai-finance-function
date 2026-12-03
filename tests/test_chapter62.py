"""Unit tests for Chapter 62: International Comparisons and Cross-Border Shared Services."""

from pathlib import Path
import unittest

from finance_labs.chapter62 import run_chapter62_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch62_cross_border_routing.json"


class TestChapter62CrossBorderRouting(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter62_lab(DATA_PATH)
        cls.by_id = {r["request_id"]: r for r in cls.report["results"]}

    def test_xbr6201_blocks_indian_policy_applied_to_us_domestic_record(self) -> None:
        r = self.by_id["XBR-6201"]
        self.assertEqual(r["decision"], "BLOCKED_JURISDICTION_CONFLATION_ERROR")
        self.assertIn("FOREIGN_POLICY_MISAPPLIED_TO_US_DOMESTIC_RECORD", r["findings"])

    def test_xbr6202_blocks_us_pcaob_misapplied_as_foreign_statutory_duty(self) -> None:
        r = self.by_id["XBR-6202"]
        self.assertEqual(r["decision"], "BLOCKED_JURISDICTION_CONFLATION_ERROR")
        self.assertIn("US_AUDIT_EXPECTATION_MISAPPLIED_AS_FOREIGN_STATUTORY_DUTY", r["findings"])

    def test_xbr6204_holds_unresolved_cross_border_pii_transfer(self) -> None:
        r = self.by_id["XBR-6204"]
        self.assertEqual(r["decision"], "HELD_UNRESOLVED_CROSS_BORDER_DECISION")
        self.assertIn("UNVERIFIED_STAGGERED_PRIVACY_COMMENCEMENT", r["findings"])

    def test_xbr6203_and_xbr6205_route_foreign_and_us_records_cleanly_separately(self) -> None:
        self.assertEqual(self.by_id["XBR-6203"]["decision"], "ROUTED_EXPLICIT_FOREIGN_ENTITY_PACK")
        self.assertEqual(self.by_id["XBR-6205"]["decision"], "ROUTED_US_DOMESTIC_BASELINE")
        self.assertEqual(self.report["summary"]["blocked_or_held"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
