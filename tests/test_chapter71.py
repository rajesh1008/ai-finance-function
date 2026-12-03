"""Unit tests for Chapter 71: Scaling With Ownership Intact."""

from pathlib import Path
import unittest

from finance_labs.chapter71 import run_chapter71_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch71_scaling_ownership.json"


class TestChapter71ScalingOwnership(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter71_lab(DATA_PATH)
        cls.by_id = {r["wave_id"]: r for r in cls.report["results"]}

    def test_scl7101_blocks_premature_64_entity_rollout(self) -> None:
        self.assertEqual(self.by_id["SCL-7101"]["decision"], "BLOCKED_PREMATURE_UNTESTED_ENTITY_ROLLOUT")

    def test_scl7102_blocks_columbus_review_queue_overload(self) -> None:
        r = self.by_id["SCL-7102"]
        self.assertEqual(r["review_queue_utilization_pct"], "148.00")
        self.assertEqual(r["decision"], "BLOCKED_REVIEW_CAPACITY_OVERLOAD")

    def test_scl7103_blocks_missing_gbs_tower_owner(self) -> None:
        self.assertEqual(self.by_id["SCL-7103"]["decision"], "BLOCKED_MISSING_SERVICE_OWNERSHIP")

    def test_scl7104_approves_wave2_with_72pct_utilization_and_dual_owners(self) -> None:
        r = self.by_id["SCL-7104"]
        self.assertEqual(r["review_queue_utilization_pct"], "72.00")
        self.assertEqual(r["decision"], "APPROVED_BOUNDED_EXPANSION_WAVE")
        self.assertEqual(self.report["summary"]["blocked_waves"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
