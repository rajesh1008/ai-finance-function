"""Unit tests for Chapter 9 Lineage from Source Row to Board Number lab."""
import json
import unittest

from finance_labs import chapter09


class Chapter09LineageReplayTests(unittest.TestCase):
    def test_thursday_and_friday_board_totals_replay_deterministically(self) -> None:
        res = chapter09.run_lab()
        self.assertEqual(res["thursday_run"]["computed"]["gross_margin_usd"], "458000.00")
        self.assertEqual(res["friday_run"]["computed"]["gross_margin_usd"], "439600.00")
        self.assertEqual(res["margin_shift_thu_to_fri_usd"], "-18400.00")
        self.assertTrue(res["replay_verifications"]["thursday_clean_replay"]["reproducible"])
        self.assertEqual(res["replay_verifications"]["thursday_clean_replay"]["reconciliation_diff_usd"], "0.00")
        self.assertTrue(res["replay_verifications"]["friday_clean_replay"]["reproducible"])

    def test_row_level_diff_pinpoints_exact_changed_row(self) -> None:
        res = chapter09.run_lab()
        diff = res["row_level_diff"]
        self.assertEqual(diff["changed_row_count"], 1)
        row = diff["changed_rows"][0]
        self.assertEqual(row["row_id"], "ROW-904")
        self.assertEqual(row["before_amount_usd"], "112000.00")
        self.assertEqual(row["after_amount_usd"], "130400.00")
        self.assertEqual(row["amount_delta_usd"], "18400.00")

    def test_hashed_files_without_pinned_mapping_version_fail_replay(self) -> None:
        res = chapter09.run_lab()
        unpinned = res["replay_verifications"]["failure_unpinned_mapping_version"]
        self.assertFalse(unpinned["reproducible"])
        self.assertTrue(any("REPLAY_UNREPRODUCIBLE_UNPINNED_MAPPING" in r for r in unpinned["reasons"]))

    def test_wrong_mapping_version_causes_detected_reconciliation_drift(self) -> None:
        res = chapter09.run_lab()
        wrong = res["replay_verifications"]["failure_wrong_mapping_version_drift"]
        self.assertFalse(wrong["reproducible"])
        self.assertEqual(wrong["reconciliation_diff_usd"], "112000.00")

    def test_tampered_source_row_fails_snapshot_hash_check(self) -> None:
        data = json.loads(chapter09.FIXTURE_PATH.read_text())
        thu_run = chapter09.emit_runtime_lineage_run(
            "SNAP-THU", data["snapshots"]["SNAP-THU"], data["mapping_versions"], data["metric_definition"]
        )
        tampered = json.loads(json.dumps(data["snapshots"]["SNAP-THU"]["rows"]))
        tampered[0]["amount_usd"] = "890001.00"
        chk = chapter09.verify_replay(thu_run["replay_manifest"], tampered, data["mapping_versions"])
        self.assertFalse(chk["reproducible"])
        self.assertIn("INPUT_SNAPSHOT_HASH_MISMATCH", chk["reasons"])

    def test_recorded_output_replays_except_timestamp(self) -> None:
        if not chapter09.OUTPUT_PATH.exists():
            chapter09.main()
        recorded = json.loads(chapter09.OUTPUT_PATH.read_text())
        fresh = chapter09.run_lab()
        recorded.pop("executed_at_utc", None)
        fresh.pop("executed_at_utc", None)
        self.assertEqual(recorded, fresh)


if __name__ == "__main__":
    unittest.main()
