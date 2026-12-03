"""Unit tests for Chapter 42 PVM variance bridge & operational evidence lab."""

from __future__ import annotations

import unittest

from finance_labs.chapter42 import run_chapter42_lab


class TestChapter42PvmVariance(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter42_lab(out_path=None)
        cls.exact = cls.report["exact_decompositions"]
        cls.by_id = {r["bridge_id"]: r for r in cls.report["results"]}

    def test_both_conventions_reconcile_exactly_to_observed_variance(self) -> None:
        self.assertEqual(self.exact["observed_total_variance_usd"], "-68500.00")
        self.assertEqual(self.exact["convention_a"]["sum_usd"], "-68500.00")
        self.assertEqual(self.exact["convention_b"]["sum_usd"], "-68500.00")
        self.assertEqual(self.exact["convention_b"]["explicit_interaction_usd"], "4500.00")

    def test_pvm4201_dropped_interaction_and_contradicted_cause_blocked(self) -> None:
        r = self.by_id["PVM-4201"]
        self.assertEqual(r["decision"], "BLOCKED_UNRECONCILED_AND_CONTRADICTED_BRIDGE")
        self.assertEqual(r["bridge_error_usd"], "-4500.00")
        self.assertEqual(len(r["findings"]), 3)

    def test_pvm4202_undisclosed_convention_blocked(self) -> None:
        r = self.by_id["PVM-4202"]
        self.assertEqual(r["decision"], "BLOCKED_UNDISCLOSED_INTERACTION_CONVENTION")
        self.assertEqual(r["bridge_error_usd"], "0.00")

    def test_pvm4203_and_pvm4204_clean_bridges_approved(self) -> None:
        for bid in ("PVM-4203", "PVM-4204"):
            r = self.by_id[bid]
            self.assertEqual(r["decision"], "APPROVED_RECONCILED_EVIDENCE_BRIDGE")
            self.assertEqual(r["bridge_error_usd"], "0.00")
            self.assertFalse(r["posting_authority_granted"])


if __name__ == "__main__":
    unittest.main()
