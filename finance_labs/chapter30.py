"""Chapter 30: Deterministic, rebuildable group consolidation laboratory (Part V Counterexample).

Recomputes consolidated revenue, expenses, net income, Non-Controlling Interest (NCI),
Parent net income, and foreign-currency Cumulative Translation Adjustment (CTA in AOCI)
using exact Decimal math across ownership step-ups (`80% -> 90%`) while blocking release
whenever an unresolved intercompany balance exists—even when a fluent AI narrative
claims consolidation is complete (`CON-3001`).
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

Q2 = Decimal("0.01")


def _d(v: Any) -> Decimal:
    return Decimal(str(v))


def _q2(v: Decimal) -> Decimal:
    return v.quantize(Q2, rounding=ROUND_HALF_UP)


def execute_consolidation_run(fx: dict[str, Any], run: dict[str, Any]) -> dict[str, Any]:
    parent = fx["parent"]
    sub_a = fx["sub_a_acquired"]
    sub_ca = fx["sub_ca_foreign"]

    own_a = _d(run["sub_a_ownership_pct"])
    nci_pct = Decimal("1.00") - own_a
    unresolved_ic = _q2(_d(run["unresolved_ic_balance_usd"]))

    # Translate foreign subsidiary P&L at weighted-average rate & compute CTA in AOCI
    ca_rev_usd = _q2(_d(sub_ca["revenue_cad"]) * _d(sub_ca["avg_fx_rate"]))
    ca_exp_usd = _q2(_d(sub_ca["expenses_cad"]) * _d(sub_ca["avg_fx_rate"]))
    ca_cta_oci_usd = _q2(
        _d(sub_ca["opening_net_assets_cad"]) * (_d(sub_ca["closing_spot_rate"]) - _d(sub_ca["opening_spot_rate"]))
    )

    # Strictly include ONLY post-acquisition revenue & expenses for SUB-A
    p_rev = _q2(_d(parent["revenue_usd"]))
    p_exp = _q2(_d(parent["expenses_usd"]))
    a_rev = _q2(_d(sub_a["post_acquisition_revenue_usd"]))
    a_exp = _q2(_d(sub_a["post_acquisition_expenses_usd"]))
    ic_elim = _q2(_d(parent["ic_revenue_to_sub_a_usd"]))
    assert ic_elim == _q2(_d(sub_a["ic_expense_from_parent_usd"])), "Reciprocal IC elimination mismatch"

    # Consolidated line-by-line totals (100% of controlled subsidiaries minus reciprocal IC)
    consol_rev = _q2(p_rev + a_rev + ca_rev_usd - ic_elim)
    consol_exp = _q2(p_exp + a_exp + ca_exp_usd - ic_elim)
    consol_ni = _q2(consol_rev - consol_exp)

    # Non-Controlling Interest (NCI) strictly on controlled subsidiary post-acquisition net income
    sub_a_ni = _q2(a_rev - a_exp)
    nci_ni = _q2(sub_a_ni * nci_pct)
    parent_ni = _q2(consol_ni - nci_ni)

    findings: list[str] = []
    if unresolved_ic != Decimal("0.00"):
        findings.append(
            f"UNRESOLVED_IC_BLOCKS_RELEASE:unresolved_ic_usd={unresolved_ic},"
            f"ai_narrative_claimed_reconciled={run['ai_narrative_claims_reconciled']}"
        )
        decision = "HOLD_UNRECONCILED_CONSOLIDATION_DESPITE_FLUENT_NARRATIVE"
    else:
        decision = "CONSOLIDATION_REBUILT_ELIGIBLE_FOR_CAO_REVIEW"

    return {
        "run_id": run["run_id"],
        "sub_a_ownership_pct": str(own_a),
        "nci_pct": str(nci_pct),
        "decision": decision,
        "unresolved_ic_balance_usd": str(unresolved_ic),
        "ai_narrative_claims_reconciled": run["ai_narrative_claims_reconciled"],
        "pre_acquisition_sub_a_excluded_rev_usd": sub_a["pre_acquisition_revenue_usd"],
        "ic_elimination_usd": str(ic_elim),
        "consolidated_revenue_usd": str(consol_rev),
        "consolidated_expenses_usd": str(consol_exp),
        "consolidated_net_income_usd": str(consol_ni),
        "nci_net_income_usd": str(nci_ni),
        "parent_net_income_usd": str(parent_ni),
        "aoci_cta_translation_usd": str(ca_cta_oci_usd),
        "posting_authority_granted": False,
        "findings": findings,
    }


def run_chapter30_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch30_consolidation.json")
    out_file = output_path or (base / "outputs" / "ch30_consolidation_results.json")

    raw_bytes = data_file.read_bytes()
    fx = json.loads(raw_bytes.decode("utf-8"))
    results = [execute_consolidation_run(fx, r) for r in fx["runs"]]

    report = {
        "lab": "chapter30_deterministic_consolidation",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": fx["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "results": results,
        "summary": {
            "total_runs": len(results),
            "held_unreconciled_runs": sum(1 for r in results if r["decision"].startswith("HOLD_")),
            "rebuilt_clean_runs": sum(1 for r in results if r["decision"] == "CONSOLIDATION_REBUILT_ELIGIBLE_FOR_CAO_REVIEW"),
            "posting_authority_granted_count": 0,
        },
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter30_lab()
    print(json.dumps(res["summary"], indent=2))
