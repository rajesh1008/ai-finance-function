"""Unit tests for Chapter 13 Stratified Invoice Corpus & Template-Leakage lab."""
import copy
import json
import unittest

from finance_labs import chapter13


class Chapter13InvoiceCorpusTests(unittest.TestCase):
    def test_naive_random_split_leaks_templates_and_omits_hard_strata(self) -> None:
        res = chapter13.run_lab()
        naive = res["naive_random_split"]
        self.assertFalse(naive["zero_template_leakage"])
        self.assertEqual(naive["leaked_test_doc_share_percent"], "100.00")
        self.assertIn("HANDWRITTEN_AMENDMENT", naive["missing_strata_in_test"])
        self.assertIn("ADVERSARIAL_DUPLICATE_OR_TAMPERED", naive["missing_strata_in_test"])

    def test_template_disjoint_split_has_zero_leakage_and_exposes_stratum_gaps(self) -> None:
        res = chapter13.run_lab()
        disjoint = res["template_disjoint_split"]
        self.assertTrue(disjoint["zero_template_leakage"])
        self.assertEqual(disjoint["leaked_test_doc_count"], 0)
        # Clean digital POs pass 100%, while scanned/handwritten/adversarial expose 33.33% pass rates!
        per_st = disjoint["per_stratum_test_results"]
        self.assertEqual(per_st["DIGITAL_PO_CLEAN"]["pass_rate_percent"], "100.00")
        self.assertEqual(per_st["SCANNED_DEGRADED_PDF"]["pass_rate_percent"], "33.33")
        self.assertEqual(per_st["HANDWRITTEN_AMENDMENT"]["pass_rate_percent"], "33.33")
        self.assertEqual(per_st["ADVERSARIAL_DUPLICATE_OR_TAMPERED"]["pass_rate_percent"], "33.33")

    def test_unadjudicated_disagreement_blocks_golden_set_readiness(self) -> None:
        data = json.loads(chapter13.FIXTURE_PATH.read_text())
        docs = copy.deepcopy(data["documents"])
        for d in docs:
            if d["doc_id"] == "DOC-1309":
                d["adjudicated"] = False
        audit = chapter13.audit_annotations(docs)
        self.assertFalse(audit["golden_set_ready"])
        self.assertIn("DOC-1309", audit["unadjudicated_doc_ids"])

    def test_clean_fixture_annotation_audit_and_replay(self) -> None:
        if not chapter13.OUTPUT_PATH.exists():
            chapter13.main()
        recorded = json.loads(chapter13.OUTPUT_PATH.read_text())
        fresh = chapter13.run_lab()
        self.assertTrue(fresh["annotation_audit"]["golden_set_ready"])
        self.assertEqual(fresh["annotation_audit"]["exact_agreement_percent"], "87.50")
        recorded.pop("executed_at_utc", None)
        fresh.pop("executed_at_utc", None)
        self.assertEqual(recorded, fresh)


if __name__ == "__main__":
    unittest.main()
