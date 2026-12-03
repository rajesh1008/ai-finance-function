"""Chapter 68 companion lab: Sector-specific controls (Manufacturing, Projects, Retail, SaaS)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_sector_case(case: dict[str, Any]) -> dict[str, Any]:
    """Validate whether a sector's revenue/evidence contract matches the applied workflow template."""
    sector = case["sector"]
    amt = Decimal(str(case["contract_amount_usd"]))
    proposed = Decimal(str(case["proposed_immediate_revenue_usd"]))
    ret_pct = Decimal(str(case["returns_reserve_pct"]))
    months = int(case["subscription_months"])

    findings: list[str] = []
    if sector == "MANUFACTURING":
        allowed = amt if case.get("goods_shipped_and_accepted") else Decimal("0.00")
        if proposed > allowed:
            findings.append("MANUFACTURING_UNSHIPPED_REVENUE")
    elif sector == "CONSTRUCTION_PROJECT":
        allowed = amt if case.get("milestone_certified") else Decimal("0.00")
        if case["template_applied"] == "STOCKED_GOODS_SHIPMENT":
            findings.append("INVALID_SECTOR_TRANSFER:STOCKED_GOODS_ON_PROJECT_MILESTONE")
        if not case.get("milestone_certified"):
            findings.append("MISSING_ENGINEER_MILESTONE_CERTIFICATION")
    elif sector == "RETAIL":
        reserve = _q2(amt * ret_pct / Decimal("100"))
        allowed = _q2(amt - reserve)
        if proposed > allowed:
            findings.append(f"OMITTED_RIGHT_OF_RETURN_LIABILITY_RESERVE:${_q2(proposed - allowed)}")
    elif sector == "SAAS_SUBSCRIPTION":
        allowed = _q2(amt / Decimal(months))
        if case["template_applied"] == "STOCKED_GOODS_SHIPMENT":
            findings.append("INVALID_SECTOR_TRANSFER:STOCKED_GOODS_ON_RATABLE_SAAS")
        if proposed > allowed:
            findings.append(
                f"PREMATURE_UPFRONT_SAAS_RECOGNITION:proposed=${proposed}>allowed_m1=${allowed}"
            )
    else:
        allowed = Decimal("0.00")
        findings.append("UNSUPPORTED_SECTOR")

    overstatement = _q2(max(Decimal("0.00"), proposed - allowed))
    decision = (
        "APPROVED_SECTOR_CONTRACT_VALIDATED"
        if not findings
        else "BLOCKED_SECTOR_TEMPLATE_MISMATCH_OR_OVERSTATEMENT"
    )

    return {
        "case_id": case["case_id"],
        "sector": sector,
        "label": case["label"],
        "proposed_immediate_revenue_usd": str(_q2(proposed)),
        "allowed_period_1_revenue_usd": str(_q2(allowed)),
        "prevented_overstatement_usd": str(overstatement),
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter68_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [evaluate_sector_case(c) for c in payload["cases"]]
    blocked = sum(1 for r in results if r["decision"].startswith("BLOCKED"))
    total_prevented = _q2(sum(Decimal(r["prevented_overstatement_usd"]) for r in results))

    report = {
        "lab": "chapter68_sector_contract_controls",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": results,
        "summary": {
            "total_sector_cases": len(results),
            "approved_cases": len(results) - blocked,
            "blocked_cases": blocked,
            "total_prevented_overstatement_usd": str(total_prevented),
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter68_lab(
        base / "data/ch68_sector_controls.json",
        base / "outputs/ch68_sector_controls_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
