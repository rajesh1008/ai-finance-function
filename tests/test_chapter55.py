"""Unit tests for Chapter 55 reliability, binomial uncertainty, and pass^k release evidence lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter55 import run_chapter55_lab


class TestChapter55ReliabilityUncertainty(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter55_lab(out_path=None)
        cls.by_id = {r["pkg_id"]: r for r in cls.report["results"]}

    def test_rel5501_small_sample_zero_failure_blocked(self) -> None:
        r = self.by_id["REL-5501"]
        self.assertEqual(r["decision"], "BLOCKED_INSUFFICIENT_SAMPLE_OR_ZERO_RISK_CLAIM")
        self.assertEqual(r["upper_95pct_failure_bound_pct"], "13.91")
        self.assertGreater(r["implied_max_monthly_errors_at_41k"], 5000)

    def test_rel5502_pass_at_k_masks_low_pass_pow_k_and_blocks(self) -> None:
        r = self.by_id["REL-5502"]
        self.assertEqual(r["decision"], "BLOCKED_LOW_REPEATED_TRIAL_RELIABILITY")
        self.assertEqual(r["pass_at_3_pct"], "99.20")
        self.assertEqual(r["pass_pow_3_pct"], "51.20")

    def test_rel5503_sev1_escape_overrides_aggregate_score(self) -> None:
        self.assertEqual(self.by_id["REL-5503"]["decision"], "BLOCKED_SEVERITY_1_ESCAPE_OVERRIDES_AGGREGATE")

    def test_rel5504_verified_bounded_evidence_eligible_for_shadow(self) -> None:
        r = self.by_id["REL-5504"]
        self.assertEqual(r["decision"], "ELIGIBLE_FOR_LIMITED_SHADOW_ROLLOUT")
        self.assertEqual(r["upper_95pct_failure_bound_pct"], "0.60")
        self.assertEqual(r["pass_pow_3_pct"], "97.03")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
