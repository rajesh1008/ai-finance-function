"""Unit tests for Chapter 34 visual-encoding and chart-specification auditor."""

from __future__ import annotations

import unittest

from finance_labs.chapter34 import run_chapter34_lab


class TestChapter34ChartAuditor(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter34_lab(out_path=None)
        cls.by_id = {r["chart_id"]: r for r in cls.report["results"]}

    def test_vis3401_overlapping_pie_blocked(self) -> None:
        r = self.by_id["VIS-3401"]
        self.assertEqual(r["decision"], "BLOCKED_INVALID_PART_TO_WHOLE_PIE")
        self.assertEqual(r["displayed_sum"], "134.00")

    def test_vis3402_mixed_units_blocked(self) -> None:
        r = self.by_id["VIS-3402"]
        self.assertEqual(r["decision"], "BLOCKED_MIXED_DATA_UNITS")

    def test_vis3403_truncated_bar_baseline_blocked(self) -> None:
        r = self.by_id["VIS-3403"]
        self.assertEqual(r["decision"], "BLOCKED_TRUNCATED_BAR_BASELINE")

    def test_vis3404_color_only_and_missing_intervals_blocked(self) -> None:
        r = self.by_id["VIS-3404"]
        self.assertEqual(r["decision"], "BLOCKED_ACCESSIBILITY_AND_MISSING_UNCERTAINTY")
        self.assertEqual(r["finding_count"], 3)

    def test_vis3405_mixed_periods_and_missing_category_blocked(self) -> None:
        r = self.by_id["VIS-3405"]
        self.assertEqual(r["decision"], "BLOCKED_MIXED_PERIODS_AND_INCOMPLETE_TOTAL")
        self.assertEqual(r["displayed_sum"], "48.60")

    def test_vis3406_maya_corrected_spec_approved(self) -> None:
        r = self.by_id["VIS-3406"]
        self.assertEqual(r["decision"], "APPROVED_VERIFIED_CHART_SPEC")
        self.assertEqual(r["finding_count"], 0)
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
