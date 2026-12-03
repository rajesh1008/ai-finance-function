"""Unit tests for Chapter 36 independent clean-directory auditor replay lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter36 import run_chapter36_lab


class TestChapter36AuditorReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter36_lab(out_path=None)
        cls.by_id = {r["pack_id"]: r for r in cls.report["results"]}

    def test_aud3601_confident_transcript_without_source_blocked(self) -> None:
        r = self.by_id["AUD-3601"]
        self.assertEqual(r["decision"], "BLOCKED_UNREPRODUCIBLE_TRANSCRIPT_ONLY")
        self.assertFalse(r["auditor_replay_passed"])
        self.assertFalse(r["chat_transcript_consulted"])

    def test_aud3602_source_hash_mismatch_blocked(self) -> None:
        r = self.by_id["AUD-3602"]
        self.assertEqual(r["decision"], "BLOCKED_SOURCE_HASH_MISMATCH")
        self.assertFalse(r["auditor_replay_passed"])

    def test_aud3603_contradicting_evidence_logged_as_discrepancy(self) -> None:
        r = self.by_id["AUD-3603"]
        self.assertEqual(r["decision"], "FLAGGED_AUDIT_DISCREPANCY_LOGGED")
        self.assertFalse(r["auditor_replay_passed"])
        self.assertEqual(r["discrepancy_log"][0]["variance_usd"], "75000.00")

    def test_aud3604_clean_directory_independent_replay_passes(self) -> None:
        r = self.by_id["AUD-3604"]
        self.assertEqual(r["decision"], "REPRODUCED_INDEPENDENTLY_CLEAN_DIR")
        self.assertTrue(r["auditor_replay_passed"])
        self.assertFalse(r["chat_transcript_consulted"])
        self.assertEqual(r["recomputed_adjustment_usd"], "320000.00")
        self.assertEqual(r["recomputed_report_pct"], "30.50")
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
