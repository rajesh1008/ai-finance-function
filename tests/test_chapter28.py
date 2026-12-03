"""Unit tests for Chapter 28 close dependency-graph (DAG) and reopening simulator."""

import unittest

from finance_labs.chapter28 import run_chapter28_lab


class TestChapter28CloseDAG(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter28_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_notification_sent_cannot_mark_task_complete(self) -> None:
        r = self.by_id["CLS-2801"]
        self.assertEqual(r["decision"], "BLOCKED_NOTIFICATION_IS_NOT_REVIEWER_ACCEPTANCE")
        self.assertEqual(r["resulting_status"], "PENDING_REVIEWER_ACCEPTANCE")

    def test_downstream_consolidation_blocked_on_unresolved_prereq(self) -> None:
        r = self.by_id["CLS-2802"]
        self.assertEqual(r["decision"], "BLOCKED_UNRESOLVED_PREREQUISITE_DEPENDENCY")
        self.assertIn("T-ENT-SIGNOFF", r["unresolved_prereqs"])

    def test_unauthorized_reopen_blocked_and_authorized_reopen_preserves_v1(self) -> None:
        r_a = self.by_id["CLS-2803A"]
        r_b = self.by_id["CLS-2803B"]
        self.assertEqual(r_a["decision"], "BLOCKED_UNAUTHORIZED_PERIOD_REOPEN")
        self.assertEqual(r_b["decision"], "REOPENED_PRESERVING_IMMUTABLE_V1_SNAPSHOT")
        self.assertTrue(r_b["prior_signed_snapshot_preserved"])
        self.assertEqual(r_b["new_active_version"], 2)
        self.assertIn("T-CONSOL-GROUP", r_b["downstream_invalidated"])

    def test_automating_non_critical_task_saves_zero_close_days(self) -> None:
        r = self.by_id["CLS-2804"]
        self.assertEqual(r["baseline_close_days"], "11.0")
        self.assertEqual(r["post_automation_close_days"], "11.0")
        self.assertEqual(r["days_saved_on_close"], "0.0")


if __name__ == "__main__":
    unittest.main()
