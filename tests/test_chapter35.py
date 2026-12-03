"""Unit tests for Chapter 35 controlled board-pack release builder."""

from __future__ import annotations

import unittest

from finance_labs.chapter35 import run_chapter35_lab


class TestChapter35BoardPackRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter35_lab(out_path=None)
        cls.by_id = {r["release_id"]: r for r in cls.report["results"]}

    def test_brd3501_stale_post_signoff_refresh_blocked(self) -> None:
        r = self.by_id["BRD-3501"]
        self.assertEqual(r["decision"], "BLOCKED_STALE_POST_SIGNOFF_METRIC_REFRESH")
        self.assertTrue(any("rev_drift_musd=-1.60" in f for f in r["findings"]))

    def test_brd3502_unapproved_narrative_blocked(self) -> None:
        r = self.by_id["BRD-3502"]
        self.assertEqual(r["decision"], "BLOCKED_UNAPPROVED_NARRATIVE_BLOCK")

    def test_brd3503a_undisclosed_dispute_blocked(self) -> None:
        r = self.by_id["BRD-3503A"]
        self.assertEqual(r["decision"], "BLOCKED_UNDISCLOSED_ACTIVE_DISPUTE")

    def test_brd3503b_explicit_provisional_dispute_released(self) -> None:
        r = self.by_id["BRD-3503B"]
        self.assertEqual(r["decision"], "RELEASED_WITH_EXPLICIT_DISPUTE_DISCLOSURE")
        self.assertEqual(r["disclosed_disputes"], 1)

    def test_brd3504_sec_10q_tieout_gap_blocked(self) -> None:
        r = self.by_id["BRD-3504"]
        self.assertEqual(r["decision"], "BLOCKED_INTERNAL_VS_SEC_FILING_TIEOUT_GAP")
        self.assertTrue(any("gap_musd=0.60" in f for f in r["findings"]))

    def test_brd3505_frozen_board_pack_with_correction_notice_released(self) -> None:
        r = self.by_id["BRD-3505"]
        self.assertEqual(r["decision"], "RELEASED_FROZEN_BOARD_PACK")
        self.assertTrue(r["has_correction_notice"])
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
