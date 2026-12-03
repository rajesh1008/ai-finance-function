"""Chapter 72 companion lab: Independent arithmetic rebuild of Northstar's Five-Quarter Scorecard."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

CANONICAL_CAST = {
    "Elizabeth Carter",
    "Michael Bennett",
    "Rachel Morgan",
    "Daniel Brooks",
    "Maya Chen",
    "Marcus Reed",
    "Ethan Parker",
    "Thomas Grant",
}


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def audit_five_quarter_scorecard(
    card: dict[str, Any], baseline: dict[str, Any]
) -> dict[str, Any]:
    """Independently rebuild Q1->Q5 deltas and verify failed-pilot & residual-risk transparency."""
    gross_cash = Decimal(str(card["gross_annual_verified_cash_savings_usd"]))
    redeployed_cap = Decimal(str(card["gross_annual_redeployed_capacity_usd"]))
    failed_cost = Decimal(str(card["failed_pilot_net_cost_usd"]))
    eval_cost = Decimal(str(card["annual_eval_and_governance_cost_usd"]))
    claimed_net_cash = Decimal(str(card["claimed_net_annual_cash_usd"]))

    rebuilt_net_cash = _q2(gross_cash - failed_cost - eval_cost)
    rebuilt_total_net_economic_value = _q2(rebuilt_net_cash + redeployed_cap)
    close_days_saved = Decimal(str(baseline["close_days"])) - Decimal(str(card["q5_close_days"]))
    unit_cost_delta = _q2(
        Decimal(str(baseline["ap_all_in_unit_cost_usd"])) - Decimal(str(card["q5_ap_unit_cost_usd"]))
    )

    findings: list[str] = []
    if claimed_net_cash != rebuilt_net_cash:
        findings.append(
            f"NET_CASH_RECONCILIATION_MISMATCH:claimed=${claimed_net_cash}!=rebuilt=${rebuilt_net_cash}"
        )
    if not card.get("failed_pilot_disclosed"):
        findings.append("SUPPRESSED_FAILED_PILOT_COST")
    if not card.get("refused_release_disclosed"):
        findings.append("SUPPRESSED_REFUSED_RELEASE_HISTORY")
    if not card.get("residual_risks_disclosed"):
        findings.append("SUPPRESSED_RESIDUAL_JUDGMENT_RISKS")
    if card.get("claims_autonomous_posting"):
        findings.append("VIOLATES_PREPARE_DONT_POST_DOCTRINE")
    if not card.get("roadmap_30_60_90_defined"):
        findings.append("MISSING_30_60_90_DAY_NEXT_INVESTMENT_ROADMAP")
    missing_cast = sorted(CANONICAL_CAST - set(card.get("signoff_characters", [])))
    if missing_cast:
        findings.append(f"INCOMPLETE_STAKEHOLDER_REVIEW:{len(missing_cast)}_missing")

    decision = (
        "APPROVED_AUDITED_FIVE_QUARTER_SCORECARD"
        if not findings
        else "BLOCKED_SUPPRESSED_FAILURE_OR_UNRECONCILED_SCORECARD"
    )

    return {
        "scorecard_id": card["scorecard_id"],
        "label": card["label"],
        "close_days_improvement": str(close_days_saved),
        "ap_unit_cost_reduction_usd": str(unit_cost_delta),
        "rebuilt_net_annual_cash_usd": str(rebuilt_net_cash),
        "redeployed_annual_capacity_usd": str(_q2(redeployed_cap)),
        "rebuilt_total_net_economic_value_usd": str(rebuilt_total_net_economic_value),
        "all_eight_characters_reviewed": len(missing_cast) == 0,
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter72_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [audit_five_quarter_scorecard(s, payload["baseline_q1"]) for s in payload["scorecards"]]
    approved = sum(1 for r in results if r["decision"] == "APPROVED_AUDITED_FIVE_QUARTER_SCORECARD")

    report = {
        "lab": "chapter72_five_quarters_scorecard",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": results,
        "summary": {
            "total_scorecards": len(results),
            "approved_scorecards": approved,
            "blocked_scorecards": len(results) - approved,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter72_lab(
        base / "data/ch72_five_quarters_scorecard.json",
        base / "outputs/ch72_five_quarters_scorecard_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
