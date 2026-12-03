"""Unit tests for Chapter 33 grounded narrative claim verification lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter33 import run_chapter33_lab


class TestChapter33NarrativeClaims(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter33_lab(out_path=None)
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_nar3301_contradicted_causal_claim_blocked_despite_exact_numbers(self) -> None:
        r = self.by_id["NAR-3301"]
        self.assertEqual(r["decision"], "BLOCKED_CAUSAL_CLAIM_CONTRADICTED_BY_OPS_DATA")
        self.assertTrue(r["criteria"]["exact_numbers_match"])
        self.assertFalse(r["criteria"]["causal_evidence_supported"])
        self.assertFalse(r["whole_task_passed"])
        self.assertEqual(r["partial_credit_score"], "2/4")
        self.assertEqual(len(r["reviewer_notes"]), 1)

    def test_nar3302_hallucinated_magnitude_blocked(self) -> None:
        r = self.by_id["NAR-3302"]
        self.assertEqual(r["decision"], "BLOCKED_NUMERIC_MISMATCH")
        self.assertEqual(len(r["numeric_mismatches"]), 2)
        self.assertEqual(r["numeric_mismatches"][0]["delta"], "1600000.00")

    def test_nar3303_unsupported_causal_hypothesis_flagged(self) -> None:
        r = self.by_id["NAR-3303"]
        self.assertEqual(r["decision"], "FLAGGED_UNSUPPORTED_CAUSAL_HYPOTHESIS")
        self.assertTrue(r["criteria"]["exact_numbers_match"])
        self.assertFalse(r["criteria"]["causal_evidence_supported"])

    def test_nar3304_material_omission_blocked(self) -> None:
        r = self.by_id["NAR-3304"]
        self.assertEqual(r["decision"], "BLOCKED_MATERIAL_OMISSION")
        self.assertFalse(r["criteria"]["no_material_omission"])

    def test_nar3305_clean_grounded_narrative_passes_whole_task(self) -> None:
        r = self.by_id["NAR-3305"]
        self.assertEqual(r["decision"], "APPROVED_GROUNDED_NARRATIVE")
        self.assertTrue(r["whole_task_passed"])
        self.assertEqual(r["partial_credit_score"], "4/4")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
