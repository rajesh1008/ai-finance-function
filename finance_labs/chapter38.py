"""Chapter 38 companion lab: Driver-based planning, capacity constraints, and identity checks."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch38_driver_model.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch38_driver_model_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_driver_model(
    model: dict[str, Any],
    max_hours: Decimal,
    hours_per_install: Decimal,
) -> dict[str, Any]:
    """Verify operational capacity feasibility, exact Decimal driver-tree identities, and assumption ownership."""
    findings: list[str] = []
    inhouse = Decimal(model["inhouse_installs"])
    sub = Decimal(model["subcontractor_installs"])
    total_units = inhouse + sub
    price = Decimal(model["price_per_install_usd"])
    inhouse_cost = Decimal(model["inhouse_cost_per_install_usd"])
    sub_cost = Decimal(model["subcontractor_cost_per_install_usd"])

    required_hours = _q2(inhouse * hours_per_install)
    utilization_pct = _q2((required_hours / max_hours) * Decimal("100"))
    excess_hours = _q2(max(Decimal("0.00"), required_hours - max_hours))
    max_inhouse_units = max_hours / hours_per_install
    phantom_revenue = _q2(max(Decimal("0.00"), (inhouse - max_inhouse_units) * price))

    # 1. Operational capacity constraint check
    if required_hours > max_hours:
        findings.append(
            f"BINDING_CAPACITY_EXCEEDED:required_hrs={required_hours},max_hrs={max_hours},"
            f"excess_hrs={excess_hours},phantom_revenue_usd={phantom_revenue}"
        )

    # 2. Exact Decimal driver-tree accounting identities
    calc_rev = _q2(total_units * price)
    calc_cost = _q2((inhouse * inhouse_cost) + (sub * sub_cost))
    calc_gm = _q2(calc_rev - calc_cost)
    calc_gm_pct = _q2((calc_gm / calc_rev) * Decimal("100"))

    rep_rev = _q2(Decimal(model["reported_revenue_usd"]))
    rep_cost = _q2(Decimal(model["reported_direct_cost_usd"]))
    rep_gm = _q2(Decimal(model["reported_gross_margin_usd"]))

    if rep_rev != calc_rev or rep_cost != calc_cost or rep_gm != calc_gm:
        gm_gap = _q2(rep_gm - calc_gm)
        findings.append(
            f"ACCOUNTING_IDENTITY_BROKEN:rep_gm={rep_gm},calc_gm={calc_gm},gm_plug_usd={gm_gap}"
        )

    # 3. Accountable assumption register check
    for a in model.get("assumptions", []):
        if not a.get("owner") or not a.get("evidence"):
            findings.append(f"UNOWNED_OR_UNSOURCED_ASSUMPTION:{a['name']}")

    if any(f.startswith("BINDING_CAPACITY_EXCEEDED") for f in findings):
        decision = "BLOCKED_BINDING_CAPACITY_EXCEEDED"
    elif any(f.startswith("ACCOUNTING_IDENTITY_BROKEN") for f in findings):
        decision = "BLOCKED_ACCOUNTING_IDENTITY_BROKEN"
    elif any(f.startswith("UNOWNED_OR_UNSOURCED_ASSUMPTION") for f in findings):
        decision = "BLOCKED_UNOWNED_DRIVER_ASSUMPTION"
    else:
        decision = "APPROVED_RECONCILED_DRIVER_FORECAST"

    return {
        "model_id": model["model_id"],
        "label": model["label"],
        "decision": decision,
        "required_inhouse_hours": str(required_hours),
        "inhouse_utilization_pct": str(utilization_pct),
        "phantom_revenue_usd": str(phantom_revenue),
        "computed_revenue_usd": str(calc_rev),
        "computed_direct_cost_usd": str(calc_cost),
        "computed_gross_margin_usd": str(calc_gm),
        "computed_gross_margin_pct": str(calc_gm_pct),
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter38_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    max_h = Decimal(payload["max_inhouse_crew_hours"])
    h_per_u = Decimal(payload["hours_per_install"])
    results = [evaluate_driver_model(m, max_h, h_per_u) for m in payload["models"]]
    summary = {
        "total_models": len(results),
        "approved_reconciled": sum(1 for r in results if r["decision"] == "APPROVED_RECONCILED_DRIVER_FORECAST"),
        "blocked_models": sum(1 for r in results if r["decision"] != "APPROVED_RECONCILED_DRIVER_FORECAST"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter38_driver_based_planning",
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
    res = run_chapter38_lab()
    print(json.dumps(res["summary"], indent=2))
