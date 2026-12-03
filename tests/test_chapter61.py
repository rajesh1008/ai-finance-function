"""Unit tests for Chapter 61: United States: Controls, Privacy and Reporting Obligations."""

from pathlib import Path
import unittest

from finance_labs.chapter61 import run_chapter61_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch61_us_obligations.json"


class TestChapter61USObligations(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter61_lab(DATA_PATH)
        cls.by_id = {r["obligation_id"]: r for r in cls.report["results"]}

    def test_obl6101_future_effective_rule_flagged_against_premature_enforcement(self) -> None:
        r = self.by_id["OBL-6101"]
        self.assertEqual(r["applicability_status"], "NOT_YET_EFFECTIVE_MONITOR_ONLY")
        self.assertTrue(any(f.startswith("PREMATURE_ENFORCEMENT_ERROR") for f in r["findings"]))

    def test_obl6102_superseded_rule_excluded(self) -> None:
        r = self.by_id["OBL-6102"]
        self.assertEqual(r["applicability_status"], "SUPERSEDED_DO_NOT_APPLY")

    def test_obl6103_sec_attestation_not_applied_to_private_non_registrant(self) -> None:
        r = self.by_id["OBL-6103"]
        self.assertEqual(r["applicability_status"], "NOT_APPLICABLE_ENTITY_STATUS")

    def test_obl6104_voluntary_nist_separated_from_mandatory_obl6105(self) -> None:
        self.assertEqual(
            self.by_id["OBL-6104"]["applicability_status"],
            "APPLICABLE_VOLUNTARY_INTERNAL_POLICY",
        )
        self.assertEqual(
            self.by_id["OBL-6105"]["applicability_status"],
            "APPLICABLE_MANDATORY_ACTIVE",
        )
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
