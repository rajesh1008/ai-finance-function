"""Unit tests for Chapter 58: Operating the System After the Demo."""

from pathlib import Path
import unittest

from finance_labs.chapter58 import run_chapter58_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch58_outage_recovery.json"


class TestChapter58OutageRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter58_lab(DATA_PATH)
        cls.by_id = {r["incident_id"]: r for r in cls.report["results"]}

    def test_inc5801_held_open_when_latency_green_but_financial_state_inconsistent(self) -> None:
        r = self.by_id["INC-5801"]
        self.assertTrue(r["latency_slo_green"])
        self.assertFalse(r["financial_state_reconciled"])
        self.assertEqual(r["decision"], "INCIDENT_OPEN_STATE_INCONSISTENT_DESPITE_GREEN_LATENCY")
        self.assertEqual(r["unremediated_stale_drafts"], 27)
        self.assertEqual(r["unreconciled_approval_delta"], 14)

    def test_inc5802_escalated_on_duplicate_actions_and_missing_commander(self) -> None:
        r = self.by_id["INC-5802"]
        self.assertEqual(r["decision"], "INCIDENT_ESCALATED_DUPLICATE_ACTION_OR_UNOWNED")
        self.assertIn("MISSING_INCIDENT_COMMANDER", r["findings"])
        self.assertIn("DUPLICATE_EXTERNAL_ACTIONS:3", r["findings"])

    def test_inc5803_escalated_on_lost_approvals_and_broken_lineage(self) -> None:
        r = self.by_id["INC-5803"]
        self.assertEqual(r["decision"], "INCIDENT_ESCALATED_LOST_APPROVALS_OR_LINEAGE_GAP")
        self.assertIn("LOST_HUMAN_APPROVALS:6", r["findings"])
        self.assertIn("INCOMPLETE_OPENLINEAGE_RUN_TRACE", r["findings"])

    def test_inc5804_restored_only_when_telemetry_and_financial_state_reconciled(self) -> None:
        r = self.by_id["INC-5804"]
        self.assertTrue(r["latency_slo_green"])
        self.assertTrue(r["financial_state_reconciled"])
        self.assertEqual(r["decision"], "SERVICE_RESTORED_AND_STATE_RECONCILED")
        self.assertEqual(self.report["summary"]["incidents_held_open_or_escalated"], 3)
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
