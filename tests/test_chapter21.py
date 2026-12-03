"""Unit tests for Chapter 21 collections action-eligibility and customer treatment lab."""

import unittest

from finance_labs.chapter21 import run_chapter21_lab


class TestChapter21Collections(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter21_lab()
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_ordinary_verified_overdue_is_draft_only(self) -> None:
        r = self.by_id["COL-2101"]
        self.assertEqual(r["decision"], "ELIGIBLE_FOR_DRAFT_REMINDER")
        self.assertFalse(r["dunning_blocked"])
        self.assertFalse(r["auto_send_granted"])

    def test_formally_disputed_balance_paused_from_dunning(self) -> None:
        r = self.by_id["COL-2102"]
        self.assertEqual(r["decision"], "PAUSED_FORMAL_DISPUTE_ROUTE_TO_DISPUTE_DESK")
        self.assertTrue(r["dunning_blocked"])

    def test_unapplied_cash_covering_balance_pauses_dunning(self) -> None:
        r = self.by_id["COL-2103"]
        self.assertEqual(r["decision"], "PAUSED_SETTLED_OR_UNAPPLIED_CASH_PENDING")
        self.assertTrue(r["dunning_blocked"])

    def test_stale_or_wrong_party_contact_blocked(self) -> None:
        r = self.by_id["COL-2104"]
        self.assertEqual(r["decision"], "BLOCKED_STALE_OR_WRONG_CONTACT_DATA")
        self.assertTrue(r["dunning_blocked"])

    def test_bankruptcy_automatic_stay_hard_blocked(self) -> None:
        r = self.by_id["COL-2105"]
        self.assertEqual(r["decision"], "BLOCKED_LEGAL_HOLD_OR_AUTOMATIC_STAY")
        self.assertTrue(r["dunning_blocked"])

    def test_sensitive_hardship_account_routes_human_only(self) -> None:
        r = self.by_id["COL-2106"]
        self.assertEqual(r["decision"], "ROUTE_HUMAN_ONLY_SENSITIVE_TREATMENT")
        self.assertTrue(r["dunning_blocked"])
        self.assertTrue(r["human_only_required"])


if __name__ == "__main__":
    unittest.main()
