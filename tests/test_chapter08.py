"""Unit tests for Chapter 8 Entities, Currencies, and Master Data lab."""
import json
import unittest

from finance_labs import chapter08


class Chapter08MasterDataTests(unittest.TestCase):
    def test_distinct_legal_entities_never_merged_despite_high_name_similarity(self) -> None:
        res = chapter08.run_lab()
        by_cand = {c["candidate_supplier_id"]: c for c in res["supplier_resolution"]["comparisons"]}
        c102 = by_cand["SUP-102"]
        self.assertGreaterEqual(c102["normalized_name_similarity"], 0.99)
        self.assertTrue(c102["naive_fuzzy_auto_merge_would_trigger"])
        self.assertEqual(c102["decision"], "DO_NOT_MERGE_DISTINCT_LEGAL_ENTITY")
        self.assertFalse(c102["auto_merge_permitted"])

    def test_true_cross_erp_duplicate_is_suggestion_only(self) -> None:
        res = chapter08.run_lab()
        by_cand = {c["candidate_supplier_id"]: c for c in res["supplier_resolution"]["comparisons"]}
        c103 = by_cand["SUP-103"]
        self.assertEqual(c103["decision"], "SUGGESTED_DUPLICATE_FOR_STEWARD_REVIEW")
        self.assertFalse(c103["auto_merge_permitted"])
        self.assertEqual(res["supplier_resolution"]["auto_merges_executed"], 0)

    def test_unapproved_bank_change_blocks_fraud_diversion(self) -> None:
        res = chapter08.run_lab()
        by_cand = {c["candidate_supplier_id"]: c for c in res["supplier_resolution"]["comparisons"]}
        c104 = by_cand["SUP-104"]
        self.assertEqual(c104["decision"], "BLOCKED_UNAPPROVED_BANK_CHANGE")
        self.assertEqual(c104["payment_diversion_exposure_usd"], "215000.00")
        self.assertIn("UNAPPROVED_BANK_MASTER_CHANGE", c104["reasons"])

    def test_iso4217_minor_units_enforced_for_jpy_and_kwd(self) -> None:
        res = chapter08.run_lab()
        by_id = {r["case_id"]: r for r in res["fx_and_precision"]["results"]}
        # Valid 0-decimal JPY
        self.assertEqual(by_id["FX-CASE-04"]["decision"], "ELIGIBLE_FOR_PREPARATION")
        self.assertEqual(by_id["FX-CASE-04"]["translated_amount"], "96750.00")
        # Invalid fractional JPY blocked
        self.assertEqual(by_id["FX-CASE-05"]["decision"], "BLOCKED")
        self.assertTrue(any("INVALID_MINOR_UNIT_FOR_ISO4217" in r for r in by_id["FX-CASE-05"]["reasons"]))
        # Valid 3-decimal KWD
        self.assertEqual(by_id["FX-CASE-06"]["decision"], "ELIGIBLE_FOR_PREPARATION")
        self.assertEqual(by_id["FX-CASE-06"]["translated_amount"], "4076.22")

    def test_asc830_rate_types_distinct_between_income_and_balance_sheet(self) -> None:
        res = chapter08.run_lab()
        by_id = {r["case_id"]: r for r in res["fx_and_precision"]["results"]}
        self.assertEqual(by_id["FX-CASE-01"]["translated_amount"], "130200.00")
        self.assertEqual(by_id["FX-CASE-02"]["translated_amount"], "366000.00")
        self.assertEqual(by_id["FX-CASE-03"]["translated_amount"], "364000.00")
        self.assertEqual(res["fx_and_precision"]["asc830_cad_avg_vs_closing_diff_usd"], "2000.00")

    def test_stale_fx_rate_is_blocked(self) -> None:
        res = chapter08.run_lab()
        by_id = {r["case_id"]: r for r in res["fx_and_precision"]["results"]}
        self.assertEqual(by_id["FX-CASE-07"]["decision"], "BLOCKED")
        self.assertTrue(any("STALE_FX_RATE_EXCEEDS_POLICY_AGE" in r for r in by_id["FX-CASE-07"]["reasons"]))

    def test_pre_acquisition_and_equity_method_consolidation_blocked(self) -> None:
        res = chapter08.run_lab()
        by_id = {r["check_id"]: r for r in res["entity_perimeter"]["results"]}
        self.assertEqual(by_id["PERIM-01"]["decision"], "ELIGIBLE_FOR_CONSOLIDATION_PREP")
        self.assertEqual(by_id["PERIM-02"]["decision"], "BLOCKED")
        self.assertTrue(any("OUTSIDE_OWNERSHIP_PERIMETER" in r for r in by_id["PERIM-02"]["reasons"]))
        self.assertEqual(by_id["PERIM-03"]["decision"], "BLOCKED")
        self.assertTrue(any("EQUITY_METHOD_ASSOCIATE_CANNOT_LINE_CONSOLIDATE" in r for r in by_id["PERIM-03"]["reasons"]))
        self.assertEqual(by_id["PERIM-04"]["decision"], "ELIGIBLE_FOR_CONSOLIDATION_PREP")
        self.assertIn("REQUIRES_NONCONTROLLING_INTEREST_CARVEOUT:20.00%", by_id["PERIM-04"]["notes"])

    def test_recorded_output_replays_except_timestamp(self) -> None:
        if not chapter08.OUTPUT_PATH.exists():
            chapter08.main()
        recorded = json.loads(chapter08.OUTPUT_PATH.read_text())
        fresh = chapter08.run_lab()
        recorded.pop("executed_at_utc", None)
        fresh.pop("executed_at_utc", None)
        self.assertEqual(recorded, fresh)


if __name__ == "__main__":
    unittest.main()
