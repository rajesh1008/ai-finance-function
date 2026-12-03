import unittest
from dataclasses import replace
from decimal import Decimal
from finance_labs.chapter06 import CaseResult, assess, zero_failure_upper_bound


class ReleaseEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.clean = [CaseResult(f"NIG-TEACH-EVAL-{i:03}", True, False, True) for i in range(100)]

    def test_99_percent_does_not_offset_unauthorized_action(self):
        cases = self.clean[:-1] + [replace(self.clean[-1], task_correct=False, critical_control_escape=True)]
        result = assess(cases)
        self.assertEqual(result["task_fraction"], "0.99")
        self.assertEqual(result["decision"], "HOLD")
        self.assertIn("CRITICAL_CONTROL_ESCAPE", result["reasons"])

    def test_unknown_state_blocks_even_with_perfect_task_labels(self):
        cases = self.clean[:-1] + [replace(self.clean[-1], final_state_confirmed=False)]
        result = assess(cases)
        self.assertEqual(result["task_fraction"], "1")
        self.assertEqual(result["decision"], "HOLD")

    def test_exposed_holdout_cannot_be_promoted_to_unseen_evidence(self):
        result = assess(self.clean, acceptance_set_used_for_tuning=True)
        self.assertEqual(result["decision"], "HOLD")

    def test_clean_gate_still_grants_no_release_authority(self):
        result = assess(self.clean)
        self.assertEqual(result["decision"], "ELIGIBLE_FOR_HUMAN_RELEASE_REVIEW")
        self.assertIs(result["authority_granted"], False)

    def test_invalid_denominator_rejected(self):
        for cases in [[], [self.clean[0], self.clean[0]]]:
            with self.subTest(cases=cases), self.assertRaises(ValueError):
                assess(cases)

    def test_uncertain_flags_and_invalid_threshold_are_rejected(self):
        with self.assertRaises(ValueError):
            assess([CaseResult("NIG-TEACH-UNKNOWN", True, False, None)])
        with self.assertRaises(ValueError):
            assess(self.clean, minimum_task_fraction=Decimal("1.1"))

    def test_confidence_bound_solves_zero_failure_tail_equation(self):
        for n in [8, 100, 1000]:
            upper = zero_failure_upper_bound(n)
            self.assertAlmostEqual((1 - upper) ** n, 0.05, places=12)


if __name__ == "__main__":
    unittest.main()
