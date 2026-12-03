"""Chapter 44 companion lab: Incremental Capex NPV, double-counted benefit detection, and break-even analysis."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch44_capital_allocation.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch44_capital_allocation_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _annuity_factor(rate: Decimal, years: int) -> Decimal:
    factor = Decimal("0")
    denom = Decimal("1")
    one_plus = Decimal("1") + rate
    for _ in range(years):
        denom *= one_plus
        factor += Decimal("1") / denom
    return factor


def evaluate_capex_project(proj: dict[str, Any], rate: Decimal, years: int) -> dict[str, Any]:
    """Audit Capex appraisal for duplicate capacity pools, sunk costs, break-even adoption, and NPV."""
    findings: list[str] = []
    af = _annuity_factor(rate, years)
    capex = Decimal(proj["initial_capex_usd"])
    sunk = Decimal(proj["sunk_cost_included_usd"])
    run_cost = Decimal(proj["annual_run_and_review_cost_usd"])
    adoption = Decimal(proj["adoption_rate"])

    # Detect duplicate claims on the same underlying capacity pool
    seen_pools: dict[str, Decimal] = {}
    claimed_gross = Decimal("0")
    dedup_gross = Decimal("0")
    duplicate_detected = False

    for b in proj["benefits"]:
        amt = Decimal(b["annual_gross_usd"])
        pool = b["capacity_pool_id"]
        claimed_gross += amt
        if pool in seen_pools:
            duplicate_detected = True
            findings.append(f"DOUBLE_COUNTED_CAPACITY_POOL:{pool}:duplicate_annual_usd={amt}")
        else:
            seen_pools[pool] = amt
            dedup_gross += amt

    if sunk > Decimal("0.00"):
        findings.append(f"SUNK_COST_CONTAMINATION:sunk_usd={sunk}")

    if not proj.get("benefit_owner"):
        findings.append("MISSING_ACCOUNTABLE_BENEFIT_OWNER")

    claimed_net_cf = claimed_gross * adoption - run_cost
    true_net_cf = dedup_gross * adoption - run_cost
    claimed_npv = _q2(-(capex + sunk) + claimed_net_cf * af)
    true_npv = _q2(-capex + true_net_cf * af)

    # Break-even adoption rate required for true incremental NPV == 0
    required_annual_cf = capex / af
    breakeven_adoption_pct = _q2(((required_annual_cf + run_cost) / dedup_gross) * Decimal("100"))

    if true_npv <= Decimal("0.00"):
        findings.append(f"NEGATIVE_INCREMENTAL_NPV:true_npv_usd={true_npv},breakeven_adoption_pct={breakeven_adoption_pct}%")

    if duplicate_detected:
        decision = "BLOCKED_DOUBLE_COUNTED_CAPACITY_BENEFIT"
    elif sunk > Decimal("0.00"):
        decision = "BLOCKED_SUNK_COST_INCLUDED"
    elif true_npv <= Decimal("0.00") or not proj.get("benefit_owner"):
        decision = "BLOCKED_NEGATIVE_NPV_OR_UNOWNED_BENEFIT"
    else:
        decision = "APPROVED_INVESTMENT_COMMITTEE_PACK"

    return {
        "project_id": proj["project_id"],
        "label": proj["label"],
        "decision": decision,
        "claimed_npv_usd": str(claimed_npv),
        "true_incremental_npv_usd": str(true_npv),
        "annual_true_net_cash_flow_usd": str(_q2(true_net_cf)),
        "breakeven_adoption_pct": str(breakeven_adoption_pct),
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter44_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    rate = Decimal(payload["discount_rate"])
    years = int(payload["horizon_years"])
    results = [evaluate_capex_project(p, rate, years) for p in payload["projects"]]
    summary = {
        "total_projects": len(results),
        "approved_packs": sum(1 for r in results if r["decision"] == "APPROVED_INVESTMENT_COMMITTEE_PACK"),
        "blocked_projects": sum(1 for r in results if r["decision"] != "APPROVED_INVESTMENT_COMMITTEE_PACK"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter44_capital_allocation_appraisal",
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
    res = run_chapter44_lab()
    print(json.dumps(res["summary"], indent=2))
