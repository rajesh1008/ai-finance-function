"""Chapter 41 companion lab: Correlated scenario feasibility, cash stress testing, and decision triggers."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch41_scenario_stress.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch41_scenario_stress_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_scenario(
    scn: dict[str, Any],
    opening_cash: Decimal,
    base_revolver: Decimal,
    min_liquidity_trigger: Decimal,
) -> dict[str, Any]:
    """Check economic correlation feasibility, interval-vs-scenario discipline, ASC 230 cash roll, and triggers."""
    findings: list[str] = []
    vol = Decimal(scn["volume_delta_pct"])
    labor = Decimal(scn["direct_labor_delta_pct"])
    wc = Decimal(scn["working_capital_draw_delta_pct"])

    # Gate 1: Economic correlation / feasibility check
    # Large positive volume surge (>= +15%) cannot simultaneously cut direct labor <= -5% and shrink WC <= -10%
    if vol >= Decimal("15.00") and (labor <= Decimal("-5.00") or wc <= Decimal("-10.00")):
        findings.append(
            f"ECONOMICALLY_INFEASIBLE_COMBINATION:vol={vol}%,direct_labor={labor}%,wc_draw={wc}%"
        )

    # Gate 2: Probability-calibration vs conditional-scenario separation
    if scn.get("claims_calibrated_probability", False) and not scn.get("has_empirical_distribution", False):
        findings.append(
            f"SCENARIO_MISLABELED_AS_PROBABILITY:classification={scn['classification']}"
        )

    # Gate 3: Exact Decimal cash-flow statement reconciliation (US GAAP ASC 230 / IAS 7 categories)
    cfo = Decimal(scn["operating_cash_musd"])
    cfi = Decimal(scn["investing_cash_musd"])
    cff = Decimal(scn["financing_cash_musd"])
    ending_cash = _q2(opening_cash + cfo + cfi + cff)
    revolver_avail = _q2(base_revolver + Decimal(scn["revolver_headroom_delta_musd"]))
    pre_mitigation_liquidity = _q2(ending_cash + revolver_avail)

    trigger_breached = pre_mitigation_liquidity < min_liquidity_trigger
    liquidity_shortfall = _q2(max(Decimal("0.00"), min_liquidity_trigger - pre_mitigation_liquidity))
    mitigation = Decimal(scn["mitigation_capex_deferral_musd"])
    post_mitigation_liquidity = _q2(pre_mitigation_liquidity + mitigation)

    if any(f.startswith("ECONOMICALLY_INFEASIBLE") for f in findings):
        decision = "BLOCKED_ECONOMICALLY_INFEASIBLE_SCENARIO"
    elif any(f.startswith("SCENARIO_MISLABELED") for f in findings):
        decision = "BLOCKED_SCENARIO_MISLABELED_AS_PROBABILITY"
    elif trigger_breached:
        decision = "STRESS_TRIGGER_ACTIVATED_MITIGATION_READY"
    else:
        decision = "APPROVED_CONDITIONAL_SCENARIO_PLAN"

    return {
        "scenario_id": scn["scenario_id"],
        "label": scn["label"],
        "decision": decision,
        "ending_cash_musd": str(ending_cash),
        "available_revolver_musd": str(revolver_avail),
        "pre_mitigation_total_liquidity_musd": str(pre_mitigation_liquidity),
        "liquidity_trigger_breached": trigger_breached,
        "liquidity_shortfall_musd": str(liquidity_shortfall),
        "post_mitigation_total_liquidity_musd": str(post_mitigation_liquidity),
        "trigger_action_id": scn.get("trigger_action_id") if trigger_breached else None,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter41_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    op_cash = Decimal(payload["opening_cash_musd"])
    base_rev = Decimal(payload["baseline_revolver_headroom_musd"])
    min_liq = Decimal(payload["min_total_liquidity_trigger_musd"])
    results = [evaluate_scenario(s, op_cash, base_rev, min_liq) for s in payload["scenarios"]]
    summary = {
        "total_scenarios": len(results),
        "approved_or_mitigated": sum(1 for r in results if not r["decision"].startswith("BLOCKED_")),
        "blocked_scenarios": sum(1 for r in results if r["decision"].startswith("BLOCKED_")),
        "triggers_activated": sum(1 for r in results if r["liquidity_trigger_breached"]),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter41_scenarios_stress_decisions",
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
    res = run_chapter41_lab()
    print(json.dumps(res["summary"], indent=2))
