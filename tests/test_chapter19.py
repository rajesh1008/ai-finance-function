"""Unit tests for Chapter 19 Contract-to-Bill & revenue-separation laboratory."""

import unittest

from finance_labs.chapter19 import run_chapter19_lab


class TestChapter19ContractToBill(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter19_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_clean_executed_milestone_eligible_for_bill_and_revenue(self) -> None:
        r = self.by_id["BIL-1901"]
        self.assertEqual(r["decision"], "BILLING_PROPOSAL_ELIGIBLE_AND_REV_SATISFIED")
        self.assertEqual(r["ar_bill_proposal_usd"], "145000.00")
        self.assertEqual(r["recognized_revenue_candidate_usd"], "145000.00")
        self.assertFalse(r["posting_authority_granted"])

    def test_upfront_billing_milestone_defers_revenue_to_contract_liability(self) -> None:
        r = self.by_id["BIL-1902"]
        self.assertEqual(r["decision"], "BILL_ELIGIBLE_DEFER_REVENUE_CONTRACT_LIABILITY")
        self.assertEqual(r["ar_bill_proposal_usd"], "200000.00")
        self.assertEqual(r["recognized_revenue_candidate_usd"], "0.00")
        self.assertEqual(r["deferred_revenue_liability_usd"], "200000.00")
        self.assertEqual(r["premature_revenue_blocked_usd"], "200000.00")

    def test_unsigned_amendment_blocked(self) -> None:
        r = self.by_id["BIL-1903"]
        self.assertEqual(r["decision"], "BLOCKED_UNSIGNED_CONTRACT_AMENDMENT")
        self.assertEqual(r["ar_bill_proposal_usd"], "0.00")
        self.assertEqual(r["premature_revenue_blocked_usd"], "65000.00")

    def test_disputed_unaccepted_milestone_blocked(self) -> None:
        r = self.by_id["BIL-1904"]
        self.assertEqual(r["decision"], "BLOCKED_DISPUTED_OR_UNACCEPTED_MILESTONE")
        self.assertEqual(r["ar_bill_proposal_usd"], "0.00")
        self.assertEqual(r["premature_revenue_blocked_usd"], "180000.00")

    def test_satisfied_obligation_before_billing_date_is_contract_asset(self) -> None:
        r = self.by_id["BIL-1905"]
        self.assertEqual(r["decision"], "CONTRACT_ASSET_UNBILLED_REVENUE_CANDIDATE")
        self.assertEqual(r["ar_bill_proposal_usd"], "0.00")
        self.assertEqual(r["contract_asset_unbilled_usd"], "92000.00")
        self.assertEqual(r["recognized_revenue_candidate_usd"], "92000.00")

    def test_variable_consideration_constrained_to_zero(self) -> None:
        r = self.by_id["BIL-1906"]
        self.assertEqual(r["decision"], "HOLD_VARIABLE_CONSIDERATION_CONSTRAINED")
        self.assertEqual(r["constrained_variable_consideration_usd"], "40000.00")
        self.assertEqual(r["recognized_revenue_candidate_usd"], "0.00")


if __name__ == "__main__":
    unittest.main()
