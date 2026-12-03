"""Transparent, synthetic first-wave portfolio selection; never production approval."""

import csv
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
from itertools import combinations
import json
from pathlib import Path

GATES = ("data_permission", "baseline_contract", "operating_owner",
         "authority_boundary", "dependency_ready", "review_capacity")
WEIGHTS = {"decision_value": 35, "evidence_readiness": 25,
           "delivery_feasibility": 20, "reuse": 20}


def rank_portfolio(rows, *, expert_budget=80, engineering_budget=120,
                   max_projects=2, review_day=10, weights=None):
    weights = WEIGHTS if weights is None else weights
    if set(weights) != set(WEIGHTS) or sum(weights.values()) != 100 or any(v < 0 for v in weights.values()):
        raise ValueError("weights_must_cover_four_criteria_and_sum_to_100")
    if min(expert_budget, engineering_budget, max_projects, review_day) < 0:
        raise ValueError("negative_budget_or_case_day")
    if len({r["candidate_id"] for r in rows}) != len(rows):
        raise ValueError("duplicate_candidate")
    evaluated = []
    for row in rows:
        if any(row[g] not in {"met", "not_met", "unknown"} for g in GATES):
            raise ValueError("unknown_gate_status")
        ratings = {name: int(row[name]) for name in weights}
        if any(v < 1 or v > 5 for v in ratings.values()):
            raise ValueError("rating_outside_1_to_5")
        expert, engineering = int(row["expert_hours"]), int(row["engineering_hours"])
        if min(expert, engineering) < 0:
            raise ValueError("negative_resource_request")
        start, end = int(row["evidence_day"]), int(row["evidence_valid_until_day"])
        if start > end:
            raise ValueError("invalid_evidence_interval")
        reasons = [g for g in GATES if row[g] != "met"]
        if not start <= review_day <= end:
            reasons.append("evidence_not_current")
        score = sum(Decimal(ratings[name]) * weight / 5 for name, weight in weights.items())
        evaluated.append({"candidate_id": row["candidate_id"], "title": row["title"],
                          "score": str(score), "gate_eligible": not reasons,
                          "excluded_reasons": reasons, "expert_hours": expert,
                          "engineering_hours": engineering, "overlap_group": row["overlap_group"]})
    ranked = sorted((r for r in evaluated if r["gate_eligible"]),
                    key=lambda r: (-Decimal(r["score"]), r["candidate_id"]))
    best, best_score, best_ids = (), Decimal(-1), ()
    for size in range(min(max_projects, len(ranked)) + 1):
        for selection in combinations(ranked, size):
            groups = [r["overlap_group"] for r in selection]
            if len(set(groups)) != len(groups):
                continue
            if sum(r["expert_hours"] for r in selection) > expert_budget:
                continue
            if sum(r["engineering_hours"] for r in selection) > engineering_budget:
                continue
            score = sum((Decimal(r["score"]) for r in selection), Decimal(0))
            identifiers = tuple(sorted(r["candidate_id"] for r in selection))
            if score > best_score or (score == best_score and identifiers < best_ids):
                best, best_score, best_ids = selection, score, identifiers
    return {"case_review_day": review_day, "weights": weights,
            "budgets": {"expert_hours": expert_budget, "engineering_hours": engineering_budget,
                        "max_projects": max_projects},
            "candidates": evaluated, "eligible_ranked_ids": [r["candidate_id"] for r in ranked],
            "selected_ids": list(best_ids), "selected_score_sum": str(best_score),
            "selected_expert_hours": sum(r["expert_hours"] for r in best),
            "selected_engineering_hours": sum(r["engineering_hours"] for r in best),
            "production_authorized": False,
            "limits": "Ordinal ratings and gate states are invented teaching assumptions. The result allocates a bounded non-posting investigation, not production authority, a return forecast or legal clearance."}


def run():
    root = Path(__file__).resolve().parents[1]
    fixture = root / "data/ch04_portfolio_fixture.csv"
    with fixture.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return {"executed_at_utc": datetime.now(timezone.utc).isoformat(),
            "classification": "Entirely synthetic portfolio, ratings, approval states and planned resource allocations.",
            "fixture": "data/ch04_portfolio_fixture.csv",
            "fixture_sha256": hashlib.sha256(fixture.read_bytes()).hexdigest(),
            "case_clock": "Relative Q1 days; no calendar year or legal effective date is implied.",
            "base_case": rank_portfolio(rows),
            "scarce_capacity_case": rank_portfolio(rows, expert_budget=60, engineering_budget=90),
            "evidence_weighted_case": rank_portfolio(rows, weights={"decision_value":15,"evidence_readiness":45,"delivery_feasibility":20,"reuse":20}),
            "expired_evidence_case": rank_portfolio(rows, review_day=25)}


if __name__ == "__main__":
    result = run()
    output = Path(__file__).resolve().parents[1] / "outputs/ch04_portfolio_results.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k:{"selected_ids":v["selected_ids"],"expert_hours":v["selected_expert_hours"],"engineering_hours":v["selected_engineering_hours"],"score_sum":v["selected_score_sum"]} for k,v in result.items() if k.endswith("case")},indent=2))
