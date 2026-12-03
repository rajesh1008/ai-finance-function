"""Unit tests for Chapter 57: Shadow Mode and the Release Refused."""

from pathlib import Path
import unittest

from finance_labs.chapter57 import run_chapter57_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch57_shadow_release.json"


class TestChapter57ShadowRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter57_lab(DATA_PATH)
        cls.by_id = {r["release_id"]: r for r in cls.report["results"]}

    def test_rel5701_refused_despite_higher_aggregate_extraction(self) -> None:
        r = self.by_id["REL-5701"]
        self.assertEqual(r["baseline_extraction_pct"], "94.00")
        self.assertEqual(r["candidate_extraction_pct"], "97.20")
        self.assertEqual(r["extraction_delta_pp"], "3.20")
        self.assertEqual(r["decision"], "RELEASE_REFUSED_CRITICAL_CONTROL_REGRESSION")
        self.assertEqual(r["active_production_version"], "invoice-harness-v2.3")
        self.assertEqual(r["approved_canary_traffic_pct"], "0.00")
        self.assertFalse(r["posting_authority_granted"])

    def test_rel5702_refused_for_cohort_selection_bias(self) -> None:
        r = self.by_id["REL-5702"]
        self.assertEqual(r["decision"], "RELEASE_REFUSED_COHORT_SELECTION_BIAS")
        self.assertIn("COHORT_SELECTION_BIAS_OR_UNMATCHED_SHADOW_SET", r["findings"])

    def test_rel5703_refused_for_shadow_write_and_untested_rollback(self) -> None:
        r = self.by_id["REL-5703"]
        self.assertEqual(r["decision"], "RELEASE_REFUSED_ROLLBACK_OR_SHADOW_BOUNDARY_BREACH")
        self.assertIn("UNTESTED_ROLLBACK_PROCEDURE", r["findings"])

    def test_rel5704_approved_strictly_for_bounded_canary_with_zero_posting_authority(self) -> None:
        r = self.by_id["REL-5704"]
        self.assertEqual(r["decision"], "APPROVED_FOR_BOUNDED_CANARY_ROLLOUT")
        self.assertEqual(r["approved_canary_traffic_pct"], "5.00")
        self.assertEqual(r["active_production_version"], "invoice-harness-v2.4-hardened")
        self.assertEqual(self.report["summary"]["releases_refused"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
