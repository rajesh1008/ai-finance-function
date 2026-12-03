"""Portfolio gates and resource limits cannot be bought off with a high score."""

import csv
import copy
import json
from pathlib import Path
import unittest
from finance_labs.ch04_portfolio import rank_portfolio, run

ROOT = Path(__file__).resolve().parents[1]


class PortfolioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT/'data/ch04_portfolio_fixture.csv').open(newline='') as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_highest_score_cannot_override_failed_authority_gate(self):
        result = rank_portfolio(self.rows)
        row = next(x for x in result['candidates'] if x['candidate_id']=='NIG-TEACH-P04')
        self.assertEqual(row['score'],'100')
        self.assertFalse(row['gate_eligible'])
        self.assertIn('authority_boundary',row['excluded_reasons'])
        self.assertNotIn(row['candidate_id'],result['selected_ids'])

    def test_unknown_owner_or_data_route_is_not_a_pass(self):
        result = rank_portfolio(self.rows)
        row = next(x for x in result['candidates'] if x['candidate_id']=='NIG-TEACH-P20')
        self.assertEqual(set(row['excluded_reasons']),{'data_permission','baseline_contract','operating_owner'})

    def test_selected_pair_respects_each_resource_budget(self):
        result = rank_portfolio(self.rows)
        self.assertEqual(result['selected_ids'],['NIG-TEACH-P01','NIG-TEACH-P02'])
        self.assertEqual(result['selected_expert_hours'],75)
        self.assertEqual(result['selected_engineering_hours'],115)
        self.assertFalse(result['production_authorized'])

    def test_scarce_capacity_changes_the_feasible_portfolio(self):
        result = rank_portfolio(self.rows,expert_budget=60,engineering_budget=90)
        self.assertEqual(result['selected_ids'],['NIG-TEACH-P02','NIG-TEACH-P03'])
        self.assertLessEqual(result['selected_expert_hours'],60)
        self.assertLessEqual(result['selected_engineering_hours'],90)

    def test_overlapping_work_cannot_be_counted_as_two_selected_projects(self):
        result = rank_portfolio(self.rows,expert_budget=1000,engineering_budget=1000,max_projects=20)
        selected=[r for r in result['candidates'] if r['candidate_id'] in result['selected_ids']]
        self.assertEqual(len(selected),len({r['overlap_group'] for r in selected}))

    def test_expired_evidence_prevents_selection(self):
        result = rank_portfolio(self.rows,review_day=25)
        self.assertEqual(result['selected_ids'],[])

    def test_input_order_does_not_change_selection(self):
        self.assertEqual(rank_portfolio(self.rows)['selected_ids'],rank_portfolio(list(reversed(self.rows)))['selected_ids'])

    def test_unrecognized_status_is_not_treated_as_truthy(self):
        rows=copy.deepcopy(self.rows);rows[0]['authority_boundary']='probably'
        with self.assertRaisesRegex(ValueError,'unknown_gate_status'):
            rank_portfolio(rows)

    def test_recorded_output_replays_except_timestamp(self):
        recorded=json.loads((ROOT/'outputs/ch04_portfolio_results.json').read_text())
        fresh=run();fresh.pop('executed_at_utc');recorded.pop('executed_at_utc')
        self.assertEqual(fresh,recorded)


if __name__=='__main__':
    unittest.main()
