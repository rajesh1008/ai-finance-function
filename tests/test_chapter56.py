"""Unit tests for Chapter 56 benchmark transfer matrix and external-validity auditor."""

from __future__ import annotations

import unittest

from finance_labs.chapter56 import run_chapter56_lab


class TestChapter56BenchmarkTransfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter56_lab(out_path=None)
        cls.by_id = {r["claim_id"]: r for r in cls.report["results"]}

    def test_bmk5601_static_qa_to_ledger_posting_blocked(self) -> None:
        self.assertEqual(self.by_id["BMK-5601"]["decision"], "BLOCKED_INVALID_BENCHMARK_TRANSFER_SCOPE")

    def test_bmk5602_unversioned_preprint_omitting_cost_blocked(self) -> None:
        self.assertEqual(
            self.by_id["BMK-5602"]["decision"],
            "BLOCKED_MISSING_METHOD_PROVENANCE_OR_CODEV_DISCLOSURE",
        )

    def test_bmk5603_ib_modeling_to_ap_matching_blocked(self) -> None:
        self.assertEqual(self.by_id["BMK-5603"]["decision"], "BLOCKED_TASK_DOMAIN_MISMATCH")

    def test_bmk5604_bounded_transfer_with_local_replication_approved(self) -> None:
        r = self.by_id["BMK-5604"]
        self.assertEqual(r["decision"], "APPROVED_BOUNDED_BENCHMARK_TRANSFER_PLAN")
        self.assertTrue(r["is_original_synthetic_analogue"])
        self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
