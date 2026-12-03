"""Chapter 60 companion lab (Part X Counterexample): All-in FinOps verified-outcome economics."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


def _q2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_outcome_economics(
    scenario: dict[str, Any],
    volume: int,
    baseline_unit_cost: Decimal,
    stress_mult: Decimal,
) -> dict[str, Any]:
    """Compute exact Decimal all-in cost per accepted invoice and stress-test under volume drop."""
    vol = Decimal(volume)
    token_unit = Decimal(str(scenario["measured_token_and_infra_per_inv_usd"]))
    sup_unit = Decimal(str(scenario["synthetic_supervision_per_inv_usd"]))
    rework_unit = Decimal(str(scenario["synthetic_rework_per_inv_usd"]))
    eval_unit = Decimal(str(scenario["synthetic_eval_and_ops_per_inv_usd"]))
    exit_unit = Decimal(str(scenario["amortized_exit_reserve_per_inv_usd"]))
    fixed_overhead = Decimal(str(scenario["fixed_monthly_platform_overhead_usd"]))

    variable_unit = token_unit + sup_unit + rework_unit + eval_unit + exit_unit
    fixed_unit = _q2(fixed_overhead / vol)
    all_in_unit_cost = _q2(variable_unit + fixed_unit)
    monthly_total_cost = _q2(variable_unit * vol + fixed_overhead)
    baseline_monthly = _q2(baseline_unit_cost * vol)
    monthly_net_delta = _q2(baseline_monthly - monthly_total_cost)

    # -25% volume stress test: fixed overhead spreads over fewer accepted invoices
    stress_vol = (vol * stress_mult).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    stress_all_in_unit = _q2(variable_unit + (fixed_overhead / stress_vol))
    stress_monthly_net = _q2((baseline_unit_cost - stress_all_in_unit) * stress_vol)

    verified_cash = Decimal(str(scenario["verified_cash_savings_monthly_usd"]))
    redeployed_cap = Decimal(str(scenario["redeployed_capacity_monthly_usd"]))

    findings: list[str] = []
    if not scenario.get("all_in_costs_included"):
        findings.append("OMITTED_SUPERVISION_REWORK_EVAL_OR_EXIT_COSTS")
    if scenario.get("unverified_cash_headcount_claim"):
        findings.append("UNVERIFIED_CASH_HEADCOUNT_REDUCTION_CLAIM")
    if not scenario.get("is_baseline"):
        if all_in_unit_cost >= baseline_unit_cost:
            findings.append(
                f"UNIT_COST_WORSE_THAN_BASELINE:${all_in_unit_cost}>=${baseline_unit_cost}"
            )
        if stress_monthly_net <= Decimal("0.00"):
            findings.append(f"FAILS_VOLUME_STRESS_TEST:stress_net=${stress_monthly_net}")
        if (
            scenario.get("all_in_costs_included")
            and not scenario.get("unverified_cash_headcount_claim")
            and monthly_net_delta > Decimal("0.00")
            and _q2(verified_cash + redeployed_cap) != monthly_net_delta
        ):
            findings.append(
                f"BENEFIT_BRIDGE_MISMATCH:cash+cap={_q2(verified_cash + redeployed_cap)}!=net={monthly_net_delta}"
            )

    if scenario.get("is_baseline"):
        decision = "REFERENCE_BASELINE_BENCHMARK"
    elif not scenario.get("all_in_costs_included") or scenario.get("unverified_cash_headcount_claim"):
        decision = "BLOCKED_OMITTED_ALLIN_COSTS_OR_UNVERIFIED_CASH_CLAIM"
    elif all_in_unit_cost >= baseline_unit_cost:
        decision = "BLOCKED_NEGATIVE_VERIFIED_OUTCOME_ECONOMICS"
    elif findings:
        decision = "BLOCKED_STRESS_OR_BRIDGE_FAILURE"
    else:
        decision = "APPROVED_VERIFIED_OUTCOME_BUSINESS_CASE"

    return {
        "scenario_id": scenario["scenario_id"],
        "label": scenario["label"],
        "measured_token_and_infra_per_inv_usd": str(_q2(token_unit)),
        "synthetic_variable_non_token_per_inv_usd": str(_q2(sup_unit + rework_unit + eval_unit + exit_unit)),
        "fixed_overhead_per_inv_usd": str(fixed_unit),
        "all_in_cost_per_accepted_usd": str(all_in_unit_cost),
        "monthly_total_cost_usd": str(monthly_total_cost),
        "monthly_net_value_vs_baseline_usd": str(monthly_net_delta),
        "verified_cash_savings_monthly_usd": str(_q2(verified_cash)),
        "redeployed_capacity_monthly_usd": str(_q2(redeployed_cap)),
        "stress_all_in_unit_cost_usd": str(stress_all_in_unit),
        "stress_monthly_net_value_usd": str(stress_monthly_net),
        "first_pass_acceptance_pct": str(scenario["first_pass_acceptance_pct"]),
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter60_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    volume = int(payload["monthly_invoice_volume"])
    baseline_unit = Decimal(str(payload["baseline_all_in_cost_per_accepted_usd"]))
    stress_mult = Decimal(str(payload["volume_stress_multiplier"]))

    results = [
        evaluate_outcome_economics(s, volume, baseline_unit, stress_mult)
        for s in payload["scenarios"]
    ]
    approved = sum(1 for r in results if r["decision"] == "APPROVED_VERIFIED_OUTCOME_BUSINESS_CASE")
    blocked = sum(1 for r in results if r["decision"].startswith("BLOCKED"))

    report = {
        "lab": "chapter60_verified_outcome_economics",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "monthly_invoice_volume": volume,
        "baseline_all_in_cost_per_accepted_usd": str(baseline_unit),
        "results": results,
        "summary": {
            "total_scenarios": len(results),
            "approved_business_cases": approved,
            "blocked_business_cases": blocked,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter60_lab(
        base / "data/ch60_verified_outcome_economics.json",
        base / "outputs/ch60_verified_outcome_economics_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
