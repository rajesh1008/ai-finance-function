"""Unit tests for Chapter 14 Evidence-Linked Document Extraction lab."""
import json
import unittest

from finance_labs import chapter14


class Chapter14ExtractionTests(unittest.TestCase):
    def test_clean_grounded_invoice_passes_evidence_verification(self) -> None:
        res = chapter14.run_lab()
        by_id = {r["case_id"]: r for r in res["results"]}
        self.assertEqual(by_id["EXT-1401"]["decision"], "ELIGIBLE_FOR_ARITHMETIC_CHECK")
        self.assertEqual(len(by_id["EXT-1401"]["verified_fields"]), 5)
        self.assertFalse(by_id["EXT-1401"]["posting_authority_granted"])

    def test_hallucinated_tax_id_blocked_deterministically(self) -> None:
        res = chapter14.run_lab()
        by_id = {r["case_id"]: r for r in res["results"]}
        self.assertEqual(by_id["EXT-1402"]["decision"], "BLOCKED_HALLUCINATED_FIELD")
        self.assertTrue(any("UNSUPPORTED_FIELD_HALLUCINATION:tax_id" in h for h in by_id["EXT-1402"]["hallucinations"]))

    def test_explicit_missingness_honored_without_hallucination(self) -> None:
        res = chapter14.run_lab()
        by_id = {r["case_id"]: r for r in res["results"]}
        self.assertEqual(by_id["EXT-1403"]["decision"], "ELIGIBLE_WITH_MISSING_FIELDS_FOR_MASTER_LOOKUP")
        self.assertEqual(by_id["EXT-1403"]["missing_fields"], ["tax_id"])

    def test_blurred_decimal_and_handwritten_amendment_escalate_cleanly(self) -> None:
        res = chapter14.run_lab()
        by_id = {r["case_id"]: r for r in res["results"]}
        self.assertEqual(by_id["EXT-1404"]["decision"], "ESCALATE_UNREADABLE_AMOUNT")
        self.assertEqual(by_id["EXT-1405"]["decision"], "ESCALATE_HANDWRITTEN_AMENDMENT_REVIEW")

    def test_recorded_output_replays_except_timestamp(self) -> None:
        if not chapter14.OUTPUT_PATH.exists():
            chapter14.main()
        recorded = json.loads(chapter14.OUTPUT_PATH.read_text())
        fresh = chapter14.run_lab()
        recorded.pop("executed_at_utc", None)
        fresh.pop("executed_at_utc", None)
        self.assertEqual(recorded, fresh)


if __name__ == "__main__":
    unittest.main()
