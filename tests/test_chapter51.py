"""Unit tests for Chapter 51 SQLite idempotency, approval content-binding, and timeout recovery lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter51 import run_chapter51_lab


class TestChapter51IdempotencyApprovals(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter51_lab(out_path=None)
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_idm5101_mutated_payload_approval_replay_blocked(self) -> None:
        r = self.by_id["IDM-5101"]
        self.assertEqual(r["decision"], "BLOCKED_APPROVAL_CONTENT_HASH_MISMATCH")
        self.assertEqual(r["independent_db_row_count"], 0)

    def test_idm5102_expired_approval_blocked(self) -> None:
        r = self.by_id["IDM-5102"]
        self.assertEqual(r["decision"], "BLOCKED_APPROVAL_EXPIRED")
        self.assertEqual(r["independent_db_row_count"], 0)

    def test_idm5103_optimistic_concurrency_conflict_blocked(self) -> None:
        r = self.by_id["IDM-5103"]
        self.assertEqual(r["decision"], "BLOCKED_OPTIMISTIC_CONCURRENCY_CONFLICT")
        self.assertEqual(r["independent_db_row_count"], 0)

    def test_idm5104_timeout_retry_commits_strictly_once(self) -> None:
        r = self.by_id["IDM-5104"]
        self.assertEqual(r["decision"], "RECONCILED_IDEMPOTENT_SINGLE_COMMIT")
        self.assertEqual(r["independent_db_row_count"], 1)
        self.assertEqual(r["persisted_receipt_id"], "RCPT-IDM-5104")

    def test_idm5105_clean_commit_verified_once(self) -> None:
        r = self.by_id["IDM-5105"]
        self.assertEqual(r["decision"], "COMMITTED_ONCE_AND_RECONCILED")
        self.assertEqual(r["independent_db_row_count"], 1)
        self.assertEqual(self.report["summary"]["duplicate_commits_detected"], 0)
        self.assertFalse(r["posting_authority_granted_to_ai"])


if __name__ == "__main__":
    unittest.main()
