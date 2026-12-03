"""Unit tests for Chapter 12 Typed Evidence and Reliable Interfaces lab."""
import json
import unittest

from finance_labs import chapter12


class Chapter12TypedInterfaceTests(unittest.TestCase):
    def test_clean_v2_payload_passes_both_stages_without_posting_authority(self) -> None:
        res = chapter12.run_lab()
        by_id = {e["payload_id"]: e for e in res["evaluations"]}
        p1 = by_id["PAY-1201"]
        self.assertTrue(p1["stage1_schema_pass"])
        self.assertTrue(p1["stage2_semantic_pass"])
        self.assertEqual(p1["decision"], "ACCEPTED_FOR_CONTROL_GATE")
        self.assertFalse(p1["posting_authority_granted"])

    def test_part_ii_counterexample_schema_valid_cents_unit_blocked_at_stage2(self) -> None:
        res = chapter12.run_lab()
        by_id = {e["payload_id"]: e for e in res["evaluations"]}
        p2 = by_id["PAY-1202"]
        self.assertTrue(p2["stage1_schema_pass"])
        self.assertFalse(p2["stage2_semantic_pass"])
        self.assertEqual(p2["decision"], "BLOCKED_AT_STAGE_2_SEMANTIC")
        codes = {err["code"] for err in p2["errors"]}
        self.assertIn("NON_CANONICAL_MONETARY_UNIT", codes)
        self.assertIn("SOURCE_TOTAL_MISMATCH", codes)
        self.assertEqual(p2["meta"]["interpreted_total_usd"], "1080.00")
        self.assertEqual(p2["meta"]["unit_or_total_discrepancy_usd"], "106920.00")

    def test_part_ii_counterexample_schema_valid_wrong_entity_blocked_at_stage2(self) -> None:
        res = chapter12.run_lab()
        by_id = {e["payload_id"]: e for e in res["evaluations"]}
        p3 = by_id["PAY-1203"]
        self.assertTrue(p3["stage1_schema_pass"])
        self.assertFalse(p3["stage2_semantic_pass"])
        codes = {err["code"] for err in p3["errors"]}
        self.assertIn("EVIDENCE_ENTITY_MISMATCH", codes)

    def test_stage1_blocks_missing_currency_float_incompatible_version_and_shorthand(self) -> None:
        res = chapter12.run_lab()
        by_id = {e["payload_id"]: e for e in res["evaluations"]}
        self.assertEqual(by_id["PAY-1204"]["decision"], "BLOCKED_AT_STAGE_1_SCHEMA")
        self.assertEqual(by_id["PAY-1205"]["decision"], "BLOCKED_AT_STAGE_1_SCHEMA")
        self.assertEqual(by_id["PAY-1207"]["decision"], "BLOCKED_AT_STAGE_1_SCHEMA")
        self.assertEqual(by_id["PAY-1208"]["decision"], "BLOCKED_AT_STAGE_1_SCHEMA")

    def test_unregistered_document_version_blocked_at_stage2(self) -> None:
        res = chapter12.run_lab()
        by_id = {e["payload_id"]: e for e in res["evaluations"]}
        p6 = by_id["PAY-1206"]
        self.assertTrue(p6["stage1_schema_pass"])
        self.assertFalse(p6["stage2_semantic_pass"])
        self.assertIn("UNKNOWN_DOCUMENT_VERSION", {e["code"] for e in p6["errors"]})

    def test_summary_counts_and_replay_reproducibility(self) -> None:
        if not chapter12.OUTPUT_PATH.exists():
            chapter12.main()
        recorded = json.loads(chapter12.OUTPUT_PATH.read_text())
        fresh = chapter12.run_lab()
        self.assertEqual(fresh["summary"]["stage1_schema_passed"], 4)
        self.assertEqual(fresh["summary"]["stage2_semantic_passed"], 1)
        self.assertEqual(fresh["summary"]["schema_valid_but_semantically_blocked"], 3)
        recorded.pop("executed_at_utc", None)
        fresh.pop("executed_at_utc", None)
        self.assertEqual(recorded, fresh)


if __name__ == "__main__":
    unittest.main()
