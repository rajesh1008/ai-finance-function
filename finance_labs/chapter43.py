"""Chapter 43 companion lab: Decision-appropriate costing, avoidable floors, and capacity opportunity cost."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch43_costing_pricing.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch43_costing_pricing_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_pricing_proposal(prop: dict[str, Any], costs: dict[str, str]) -> dict[str, Any]:
    """Compare avoidable cost, full-absorption cost, and binding-capacity opportunity cost."""
    findings: list[str] = []
    avoidable = _q2(
        Decimal(costs["direct_materials_usd"])
        + Decimal(costs["direct_labor_usd"])
        + Decimal(costs["variable_overhead_usd"])
    )
    fixed_alloc = _q2(Decimal(costs["allocated_fixed_overhead_usd"]))
    full_absorption = _q2(avoidable + fixed_alloc)
    list_price = _q2(Decimal(costs["standard_list_price_usd"]))

    units = Decimal(prop["order_units"])
    price = _q2(Decimal(prop["offered_price_usd"]))
    idle_cap = Decimal(prop["idle_capacity_units"])
    displaced_units = max(Decimal("0"), units - idle_cap)

    unit_cm = _q2(price - avoidable)
    total_direct_cm = _q2(unit_cm * units)
    std_unit_cm = _q2(list_price - avoidable)
    opportunity_cost = _q2(displaced_units * std_unit_cm)
    net_incremental_cash = _q2(total_direct_cm - opportunity_cost)

    rec = prop["recommended_action"]
    view = prop["cost_view_used"]

    # Gate 1: Rejecting positive incremental cash by misusing full-absorption fixed overhead when idle capacity exists
    if rec == "REJECT" and net_incremental_cash > Decimal("0.00") and view == "FULL_ABSORPTION_STANDARD_COST":
        findings.append(
            f"FIXED_OVERHEAD_CONFUSED_WITH_AVOIDABLE_COST:full_cost={full_absorption},avoidable={avoidable},"
            f"forgone_cash_usd={net_incremental_cash}"
        )
        decision = "BLOCKED_FIXED_OVERHEAD_CONFUSED_WITH_AVOIDABLE_COST"
    # Gate 2: Accepting below avoidable variable cash floor
    elif rec == "ACCEPT" and price < avoidable:
        findings.append(
            f"BELOW_AVOIDABLE_CASH_FLOOR:price={price},avoidable={avoidable},cash_loss_usd={total_direct_cm}"
        )
        decision = "BLOCKED_BELOW_AVOIDABLE_CASH_FLOOR"
    # Gate 3: Accepting when binding capacity displacement turns net incremental cash negative
    elif rec == "ACCEPT" and net_incremental_cash < Decimal("0.00"):
        findings.append(
            f"IGNORES_CAPACITY_OPPORTUNITY_COST:displaced_units={displaced_units},"
            f"opportunity_cost_usd={opportunity_cost},net_cash_impact_usd={net_incremental_cash}"
        )
        decision = "BLOCKED_IGNORES_BINDING_CAPACITY_OPPORTUNITY_COST"
    else:
        decision = "APPROVED_DECISION_APPROPRIATE_PRICING_MEMO"

    return {
        "proposal_id": prop["proposal_id"],
        "label": prop["label"],
        "decision": decision,
        "avoidable_unit_cost_usd": str(avoidable),
        "full_absorption_unit_cost_usd": str(full_absorption),
        "unit_contribution_margin_usd": str(unit_cm),
        "opportunity_cost_usd": str(opportunity_cost),
        "net_incremental_cash_usd": str(net_incremental_cash),
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter43_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [evaluate_pricing_proposal(p, payload["unit_cost_structure"]) for p in payload["proposals"]]
    summary = {
        "total_proposals": len(results),
        "approved_memos": sum(1 for r in results if r["decision"] == "APPROVED_DECISION_APPROPRIATE_PRICING_MEMO"),
        "blocked_proposals": sum(1 for r in results if r["decision"] != "APPROVED_DECISION_APPROPRIATE_PRICING_MEMO"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter43_costing_pricing_limits",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "results": results,
        "summary": summary,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter43_lab()
    print(json.dumps(res["summary"], indent=2))
