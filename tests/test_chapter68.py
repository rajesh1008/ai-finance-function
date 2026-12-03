"""Unit tests for Chapter 68: Manufacturing, Projects, Retail and SaaS."""

from pathlib import Path
import unittest

from finance_labs.chapter68 import run_chapter68_lab

DATA_PATH = Path(__file__).resolve().parents[1] / "data/ch68_sector_controls.json"


class TestChapter68SectorControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = run_chapter68_lab(DATA_PATH)
        cls.by_id = {r["case_id"]: r for r in cls.report["results"]}

    def test_sec6801_manufacturing_stocked_goods_valid(self) -> None:
        self.assertEqual(self.by_id["SEC-6801"]["decision"], "APPROVED_SECTOR_CONTRACT_VALIDATED")

    def test_sec6802_highway_project_blocks_uncertified_500k(self) -> None:
        r = self.by_id["SEC-6802"]
        self.assertEqual(r["decision"], "BLOCKED_SECTOR_TEMPLATE_MISMATCH_OR_OVERSTATEMENT")
        self.assertEqual(r["prevented_overstatement_usd"], "500000.00")

    def test_sec6803_retail_blocks_omitted_24k_returns_reserve(self) -> None:
        r = self.by_id["SEC-6803"]
        self.assertEqual(r["allowed_period_1_revenue_usd"], "176000.00")
        self.assertEqual(r["prevented_overstatement_usd"], "24000.00")

    def test_sec6804_saas_blocks_110k_premature_recognition(self) -> None:
        r = self.by_id["SEC-6804"]
        self.assertEqual(r["allowed_period_1_revenue_usd"], "10000.00")
        self.assertEqual(r["prevented_overstatement_usd"], "110000.00")
        self.assertEqual(self.report["summary"]["total_prevented_overstatement_usd"], "634000.00")
        self.assertEqual(self.report["summary"]["posting_authority_granted_count"], 0)


if __name__ == "__main__":
    unittest.main()
