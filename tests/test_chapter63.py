"""Unit tests for Chapter 63: Assurance, Control Testing and Board Challenge."""

from pathlib import Path
import unittest

from finance_labs.chapter63 import run_chapter63_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch63_control_assurance.json"


class TestChapter63ControlAssurance(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter63_lab(DATA_PATH)
        cls.by_id = {r["control_id"]: r for r in cls.report["results"]}

    def test_ctl6301_signed_policy_fails_on_operating_exceptions(self) -> None:
        r = self.by_id["CTL-6301"]
        self.assertTrue(r["policy_signed"])
        self.assertTrue(r["design_effective"])
        self.assertEqual(r["exception_rate_pct"], "16.00")
        self.assertEqual(r["decision"], "OPERATING_DEFICIENCY_REMEDIATION_REQUIRED")

    def test_ctl6302_design_deficiency_blocks_reliance(self) -> None:
        self.assertEqual(self.by_id["CTL-6302"]["decision"], "DESIGN_DEFICIENCY_BLOCK_RELIANCE")

    def test_ctl6303_unretested_remediation_kept_open(self) -> None:
        self.assertEqual(self.by_id["CTL-6303"]["decision"], "REMEDIATION_UNVERIFIED_KEEP_OPEN")

    def test_ctl6304_effective_design_operation_and_retest(self) -> None:
        self.assertEqual(self.by_id["CTL-6304"]["decision"], "EFFECTIVE_DESIGN_AND_OPERATION")
        self.assertEqual(self.report["summary"]["deficient_or_open_controls"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
