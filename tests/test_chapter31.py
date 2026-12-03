"""Unit tests for Chapter 31 multi-framework & SEC Inline XBRL applicability resolver."""

import unittest

from finance_labs.chapter31 import run_chapter31_lab


class TestChapter31Frameworks(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter31_lab()
        cls.by_id = {r["query_id"]: r for r in cls.report["results"]}

    def test_unspecified_jurisdiction_refused(self) -> None:
        self.assertEqual(self.by_id["FRM-3101"]["decision"], "BLOCKED_UNSPECIFIED_JURISDICTION_OR_FRAMEWORK")

    def test_ifrs18_blocked_on_domestic_us_gaap_2026(self) -> None:
        self.assertEqual(self.by_id["FRM-3102"]["decision"], "BLOCKED_CROSS_FRAMEWORK_AND_FUTURE_EFFECTIVE_DATE")

    def test_us_gaap_asc606_and_ixbrl_tag_verified(self) -> None:
        r = self.by_id["FRM-3103"]
        self.assertEqual(r["decision"], "RESOLVED_APPLICABLE_RULE_AND_IXBRL_TAG")
        self.assertEqual(r["ixbrl_tag_verified"], "us-gaap:ContractWithCustomerLiability")

    def test_indian_subsidiary_retains_indas_with_us_gaap_crosswalk(self) -> None:
        r = self.by_id["FRM-3104"]
        self.assertEqual(r["decision"], "RESOLVED_LOCAL_STATUTORY_WITH_GROUP_CROSSWALK")
        self.assertTrue(r["policy_crosswalk_required"])

    def test_ifrs18_blocked_as_not_yet_effective_for_2026_eu_entity(self) -> None:
        r = self.by_id["FRM-3105"]
        self.assertEqual(r["decision"], "BLOCKED_NOT_YET_EFFECTIVE_FOR_PERIOD")
        self.assertEqual(r["fallback_rule_id"], "IAS-1")


if __name__ == "__main__":
    unittest.main()
