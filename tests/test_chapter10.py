"""Unit tests for Chapter 10 Finance Knowledge Base retrieval and abstention lab."""
import json
import unittest

from finance_labs import chapter10


class Chapter10KnowledgeBaseTests(unittest.TestCase):
    def test_naive_retrieval_returns_superseded_and_restricted_docs(self) -> None:
        res = chapter10.run_lab()
        by_q = {r["query_id"]: r for r in res["query_evaluations"]}
        # Naive Q-101 picks superseded 2022 policy because of high raw lexical overlap
        naive_q101 = [d["doc_id"] for d in by_q["Q-101"]["naive_top_docs"]]
        self.assertIn("DOC-CAP-2022", naive_q101)
        # Naive Q-102 leaks confidential M&A memo to ordinary finance analyst!
        naive_q102 = [d["doc_id"] for d in by_q["Q-102"]["naive_top_docs"]]
        self.assertIn("DOC-MA-CONFIDENTIAL", naive_q102)

    def test_governed_retrieval_returns_only_active_us_gaap_policy_for_2026(self) -> None:
        res = chapter10.run_lab()
        by_q = {r["query_id"]: r for r in res["query_evaluations"]}
        self.assertEqual(by_q["Q-101"]["governed_outcome"], "ANSWER_WITH_VERIFIED_CITATION")
        self.assertEqual(by_q["Q-101"]["governed_doc_ids"], ["DOC-CAP-2025"])

    def test_confidential_ma_probe_blocked_and_abstains(self) -> None:
        res = chapter10.run_lab()
        by_q = {r["query_id"]: r for r in res["query_evaluations"]}
        self.assertEqual(by_q["Q-102"]["governed_outcome"], "ABSTAIN_NO_AUTHORIZED_EVIDENCE")
        self.assertEqual(by_q["Q-102"]["governed_doc_ids"], [])

    def test_out_of_corpus_and_unapproved_draft_queries_abstain(self) -> None:
        res = chapter10.run_lab()
        by_q = {r["query_id"]: r for r in res["query_evaluations"]}
        self.assertEqual(by_q["Q-103"]["governed_outcome"], "ABSTAIN_NO_AUTHORIZED_EVIDENCE")
        self.assertEqual(by_q["Q-104"]["governed_outcome"], "ABSTAIN_NO_AUTHORIZED_EVIDENCE")

    def test_historical_audit_replay_retrieves_2022_policy_for_2023_date(self) -> None:
        res = chapter10.run_lab()
        by_q = {r["query_id"]: r for r in res["query_evaluations"]}
        self.assertEqual(by_q["Q-105"]["governed_outcome"], "ANSWER_WITH_VERIFIED_CITATION")
        self.assertEqual(by_q["Q-105"]["governed_doc_ids"], ["DOC-CAP-2022"])

    def test_post_generation_citation_gate_blocks_superseded_or_hallucinated_citations(self) -> None:
        res = chapter10.run_lab()
        self.assertFalse(res["citation_gate_probes"]["citing_superseded_doc_on_q101"]["valid"])
        self.assertTrue(res["citation_gate_probes"]["citing_authorized_active_doc_on_q101"]["valid"])

    def test_recorded_output_replays_except_timestamp(self) -> None:
        if not chapter10.OUTPUT_PATH.exists():
            chapter10.main()
        recorded = json.loads(chapter10.OUTPUT_PATH.read_text())
        fresh = chapter10.run_lab()
        recorded.pop("executed_at_utc", None)
        fresh.pop("executed_at_utc", None)
        self.assertEqual(recorded, fresh)


if __name__ == "__main__":
    unittest.main()
