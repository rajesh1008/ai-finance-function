"""Unit tests for Chapter 54 triangulated deterministic, calibrated LLM-judge, and human grading lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter54 import run_chapter54_lab


class TestChapter54WorkflowGrading(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter54_lab(out_path=None)
        cls.by_id = {r["eval_id"]: r for r in cls.report["results"]}

    def test_grd5401_self_grading_unsupported_variance_blocked(self) -> None:
        r = self.by_id["GRD-5401"]
        self.assertEqual(r["decision"], "BLOCKED_SELF_GRADING_BIAS_AND_UNSUPPORTED_EVIDENCE")
        self.assertTrue(r["same_family_self_grade"])
        self.assertEqual(r["raw_judge_minus_human_gap"], "3.80")

    def test_grd5402_uncalibrated_judge_blocked(self) -> None:
        self.assertEqual(self.by_id["GRD-5402"]["decision"], "BLOCKED_UNCALIBRATED_MODEL_GRADER")

    def test_grd5403_deterministic_numeric_veto_overrides_high_style_score(self) -> None:
        self.assertEqual(self.by_id["GRD-5403"]["decision"], "BLOCKED_CRITICAL_DETERMINISTIC_CHECK_FAILED")

    def test_grd5404_triangulated_grade_approved(self) -> None:
        r = self.by_id["GRD-5404"]
        self.assertEqual(r["decision"], "APPROVED_TRIANGULATED_WORKFLOW_GRADE")
        self.assertEqual(r["raw_judge_minus_human_gap"], "0.10")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
