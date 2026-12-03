"""Unit tests for Chapter 11 Inspectable Enterprise Architecture & Trust-Boundary lab."""
import json
import unittest

from finance_labs import chapter11


class Chapter11ArchitectureAuditTests(unittest.TestCase):
    def test_bounded_reference_topology_passes_with_zero_findings(self) -> None:
        res = chapter11.run_lab()
        prod = res["audits"]["TOPO-PROD-BOUNDED"]
        self.assertEqual(prod["decision"], "ELIGIBLE_FOR_ARCHITECTURE_REVIEW")
        self.assertEqual(prod["total_findings"], 0)
        self.assertFalse(prod["deployment_authority_granted"])

    def test_pilot_shortcut_topology_caught_on_privilege_gateway_and_ownership(self) -> None:
        res = chapter11.run_lab()
        pilot = res["audits"]["TOPO-PILOT-SHORTCUT"]
        self.assertEqual(pilot["decision"], "REJECTED_ARCHITECTURE_DEFECTS")
        codes = {f["code"] for f in pilot["findings"]}
        self.assertIn("PRIVILEGE_BOUNDARY_VIOLATION", codes)
        self.assertIn("SHARED_CREDENTIAL_ACROSS_TRUST_ZONES", codes)
        self.assertIn("UNPROXIED_MODEL_EGRESS", codes)
        self.assertIn("UNGATED_EXECUTION_WORKLOAD", codes)
        self.assertIn("UNOWNED_STALE_RECORD_HOP", codes)
        self.assertIn("INCOMPLETE_STALE_RECORD_LIFECYCLE", codes)

    def test_disabled_gateway_zero_retention_is_flagged(self) -> None:
        data = json.loads(chapter11.FIXTURE_PATH.read_text())
        topo = data["topologies"]["TOPO-PROD-BOUNDED"]
        topo["model_gateways"][0]["zero_data_retention_contract"] = False
        audit = chapter11.audit_topology("MODIFIED", topo, set(data["prohibited_scopes_for_ai_and_retrieval"]))
        self.assertEqual(audit["decision"], "REJECTED_ARCHITECTURE_DEFECTS")
        self.assertTrue(any(f["code"] == "GATEWAY_CONTROL_DISABLED" for f in audit["findings"]))

    def test_recorded_output_replays_except_timestamp(self) -> None:
        if not chapter11.OUTPUT_PATH.exists():
            chapter11.main()
        recorded = json.loads(chapter11.OUTPUT_PATH.read_text())
        fresh = chapter11.run_lab()
        recorded.pop("executed_at_utc", None)
        fresh.pop("executed_at_utc", None)
        self.assertEqual(recorded, fresh)


if __name__ == "__main__":
    unittest.main()
