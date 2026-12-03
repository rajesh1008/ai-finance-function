"""Unit tests for Chapter 53 golden evaluation dataset card and adjudication validator."""

from __future__ import annotations

import unittest

from finance_labs.chapter53 import run_chapter53_lab


class TestChapter53EvalDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter53_lab(out_path=None)
        cls.by_id = {r["card_id"]: r for r in cls.report["results"]}

    def test_evl5301_pooled_adversarial_prevalence_blocked(self) -> None:
        r = self.by_id["EVL-5301"]
        self.assertEqual(r["decision"], "BLOCKED_POOLED_SYNTHETIC_PREVALENCE_DISTORTION")
        self.assertEqual(r["common_error_rate_pct"], "2.50")
        self.assertEqual(r["adversarial_error_rate_pct"], "50.00")
        self.assertEqual(r["pooled_distorted_rate_pct"], "12.00")

    def test_evl5302_holdout_contamination_blocked(self) -> None:
        self.assertEqual(self.by_id["EVL-5302"]["decision"], "BLOCKED_HOLDOUT_CONTAMINATION")

    def test_evl5303_hidden_reviewer_disagreement_blocked(self) -> None:
        self.assertEqual(self.by_id["EVL-5303"]["decision"], "BLOCKED_UNADJUDICATED_HIDDEN_DISAGREEMENT")

    def test_evl5304_clean_golden_dataset_card_approved(self) -> None:
        r = self.by_id["EVL-5304"]
        self.assertEqual(r["decision"], "APPROVED_VERSIONED_GOLDEN_EVAL_SET")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
