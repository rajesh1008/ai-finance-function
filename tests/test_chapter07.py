"""Unit tests for Chapter 7 Chart of Accounts & Dimension Data Contract lab."""
import copy
import json
import unittest
from decimal import Decimal

from finance_labs import chapter07


class Chapter07CoAContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.contract = json.loads(chapter07.FIXTURE_PATH.read_text())

    def test_fixture_contract_has_no_integrity_errors(self) -> None:
        self.assertEqual(chapter07.validate_contract_integrity(self.contract), [])

    def test_overlapping_effective_dates_rejected_at_contract_level(self) -> None:
        broken = copy.deepcopy(self.contract)
        # Overlap MAP-003A [2024-01-01, 2026-07-01) by extending it to 2026-07-15
        for m in broken["account_mappings"]:
            if m["mapping_id"] == "MAP-003A":
                m["valid_to"] = "2026-07-15"
        errors = chapter07.validate_contract_integrity(broken)
        self.assertTrue(any("OVERLAPPING_EFFECTIVE_DATES" in e for e in errors))

    def test_same_code_different_meaning_resolves_to_distinct_group_accounts(self) -> None:
        res = chapter07.run_lab()
        by_id = {e["txn_id"]: e for e in res["evaluations"]}
        # ENT-07 code 5140 -> GRP-5100 (Cost of Revenue)
        self.assertEqual(by_id["TXN-701"]["decision"], "ELIGIBLE_FOR_PREPARATION")
        self.assertEqual(by_id["TXN-701"]["resolved_group_account"], "GRP-5100")
        self.assertEqual(by_id["TXN-701"]["financial_statement"], "INCOME_STATEMENT")
        # ENT-22 code 5140 -> GRP-1620 (CIP Asset)
        self.assertEqual(by_id["TXN-702"]["decision"], "ELIGIBLE_FOR_PREPARATION")
        self.assertEqual(by_id["TXN-702"]["resolved_group_account"], "GRP-1620")
        self.assertEqual(by_id["TXN-702"]["financial_statement"], "BALANCE_SHEET")
        # Naive code-only join overstates June expense by exactly $320,000.00
        fm1 = res["failure_mode_1_same_code_different_meaning"]
        self.assertEqual(fm1["june_expense_overstatement_usd"], "320000.00")
        self.assertEqual(fm1["all_valid_expense_overstatement_usd"], "445000.00")

    def test_inactive_account_is_blocked(self) -> None:
        res = chapter07.run_lab()
        by_id = {e["txn_id"]: e for e in res["evaluations"]}
        self.assertEqual(by_id["TXN-705"]["decision"], "BLOCKED")
        self.assertTrue(
            any("ACCOUNT_INACTIVE_ON_ACCOUNTING_DATE" in r for r in by_id["TXN-705"]["reasons"])
        )

    def test_valid_account_with_wrong_entity_cost_center_is_blocked(self) -> None:
        res = chapter07.run_lab()
        by_id = {e["txn_id"]: e for e in res["evaluations"]}
        self.assertEqual(by_id["TXN-706"]["decision"], "BLOCKED")
        reasons = by_id["TXN-706"]["reasons"]
        self.assertTrue(any("INVALID_COST_CENTER_ENTITY_COMBINATION" in r for r in reasons))
        self.assertTrue(any("CROSS_VALIDATION_RULE_VIOLATION" in r for r in reasons))

    def test_missing_mandatory_dimension_is_blocked(self) -> None:
        res = chapter07.run_lab()
        by_id = {e["txn_id"]: e for e in res["evaluations"]}
        self.assertEqual(by_id["TXN-707"]["decision"], "BLOCKED")
        self.assertTrue(
            any("MISSING_MANDATORY_DIMENSION:project_id" in r for r in by_id["TXN-707"]["reasons"])
        )

    def test_mid_period_mapping_change_is_bitemporally_reproducible(self) -> None:
        res = chapter07.run_lab()
        by_id = {e["txn_id"]: e for e in res["evaluations"]}
        # ENT-29 June -> GRP-5100; ENT-29 July -> GRP-1620
        self.assertEqual(by_id["TXN-703"]["resolved_group_account"], "GRP-5100")
        self.assertEqual(by_id["TXN-704"]["resolved_group_account"], "GRP-1620")
        # Replay before vs after 2026-06-28 change ticket yields identical June totals
        self.assertTrue(res["bitemporal_replay_verification"]["reproducible_across_mapping_change"])
        self.assertEqual(res["june_contract_totals_usd"]["GRP-5100"], "240000.00")
        self.assertEqual(res["june_contract_totals_usd"]["GRP-1620"], "320000.00")
        # Type 1 overwrite distorts June by exactly $95,000.00
        self.assertEqual(
            res["failure_mode_2_mid_period_type1_overwrite"]["june_retroactive_reclassification_usd"],
            "95000.00",
        )

    def test_no_transaction_receives_posting_authority(self) -> None:
        res = chapter07.run_lab()
        self.assertEqual(res["summary_counts"]["posting_authority_granted_count"], 0)
        for ev in res["evaluations"]:
            self.assertFalse(ev["posting_authority_granted"])

    def test_coa_entity_mismatch_is_blocked(self) -> None:
        bad_txn = copy.deepcopy(self.contract["transactions"][0])
        bad_txn["coa_id"] = "COA-ACQ-MIDWEST"  # ENT-07 operates on COA-CORE-US
        ev = chapter07.evaluate_transaction(bad_txn, self.contract)
        self.assertEqual(ev["decision"], "BLOCKED")
        self.assertTrue(any("COA_ENTITY_MISMATCH" in r for r in ev["reasons"]))

    def test_recorded_output_replays_except_timestamp(self) -> None:
        if not chapter07.OUTPUT_PATH.exists():
            chapter07.main()
        recorded = json.loads(chapter07.OUTPUT_PATH.read_text())
        fresh = chapter07.run_lab()
        recorded.pop("executed_at_utc", None)
        fresh.pop("executed_at_utc", None)
        self.assertEqual(recorded, fresh)


if __name__ == "__main__":
    unittest.main()
