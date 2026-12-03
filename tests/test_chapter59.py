"""Unit tests for Chapter 59: Buying a System You Can Leave."""

from pathlib import Path
import unittest

from finance_labs.chapter59 import run_chapter59_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch59_vendor_portability.json"


class TestChapter59VendorPortability(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter59_lab(DATA_PATH)
        cls.by_id = {r["vendor_id"]: r for r in cls.report["results"]}

    def test_vnd5901_cheaper_subscription_rejected_for_missing_audit_replay_export(self) -> None:
        r = self.by_id["VND-5901"]
        self.assertEqual(r["decision"], "REJECTED_CANNOT_EXPORT_AUDIT_REPLAY_EVIDENCE")
        self.assertEqual(r["missing_audit_fields"], 8)
        self.assertEqual(r["exit_to_annual_ratio"], "4.94")
        self.assertFalse(r["round_trip_verified"])

    def test_vnd5902_rejected_for_adverse_model_change_and_lockin_terms(self) -> None:
        r = self.by_id["VND-5902"]
        self.assertTrue(r["round_trip_verified"])
        self.assertEqual(r["decision"], "REJECTED_ADVERSE_CHANGE_OR_LOCKIN_RISK")
        self.assertIn("INSUFFICIENT_MODEL_CHANGE_NOTICE:5d<30d", r["findings"])

    def test_vnd5903_rejected_for_round_trip_hash_and_decimal_mismatch(self) -> None:
        r = self.by_id["VND-5903"]
        self.assertEqual(r["decision"], "REJECTED_ROUND_TRIP_FIDELITY_FAILURE")
        self.assertEqual(r["semantic_mismatches"], 2)

    def test_vnd5904_approved_clean_portable_vendor_with_zero_posting_authority(self) -> None:
        r = self.by_id["VND-5904"]
        self.assertTrue(r["round_trip_verified"])
        self.assertEqual(r["decision"], "APPROVED_PORTABLE_VENDOR_SHORTLIST")
        self.assertEqual(r["exit_to_annual_ratio"], "0.32")
        self.assertEqual(self.report["summary"]["rejected_vendors"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
