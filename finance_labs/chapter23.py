"""Chapter 23: Working-capital cohort DSO/DPO/DIO/CCC decomposition laboratory.

Demonstrates exact-Decimal attribution separating:
- Customer-Mix Effect (NOT AI),
- Contractual Payment-Terms Effect (Commercial, NOT AI),
- Genuine Collections/Delinquency Execution Effect (attributable process improvement),
- Process-Speed Counterexample (faster internal matching without earlier bank settlement = $0 cash),
and exact denominator discipline for DSO, DIO, DPO, and Cash Conversion Cycle (CCC).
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


def weighted_dso(segments: list[dict[str, Any]]) -> Decimal:
    return _q2(
        sum(
            (_d(s["sales_share"]) * (_d(s["contract_terms_days"]) + _d(s["delinquency_days"])) for s in segments),
            Decimal("0"),
        )
    )


def run_chapter23_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch23_working_capital.json")
    out_file = output_path or (base / "outputs" / "ch23_working_capital_results.json")

    raw_bytes = data_file.read_bytes()
    fx = json.loads(raw_bytes.decode("utf-8"))
    days = _d(fx["period_days"])

    q1 = fx["q1_baseline"]
    q2 = fx["q2_actual"]
    q1_segs = {s["segment_id"]: s for s in q1["segments"]}
    q2_segs = {s["segment_id"]: s for s in q2["segments"]}

    q1_daily_sales = _d(q1["credit_sales_usd"]) / days
    q2_daily_sales = _d(q2["credit_sales_usd"]) / days

    q1_dso = weighted_dso(q1["segments"])
    q2_dso = weighted_dso(q2["segments"])
    total_dso_change = _q2(q2_dso - q1_dso)

    # Exact 3-factor decomposition (Mix -> Terms -> Delinquency Execution)
    # 1. Mix effect: Q2 weights applied to Q1 segment total DSOs minus Q1 DSO
    dso_after_mix = _q2(
        sum(
            (
                _d(q2_segs[k]["sales_share"])
                * (_d(q1_segs[k]["contract_terms_days"]) + _d(q1_segs[k]["delinquency_days"]))
                for k in q1_segs
            ),
            Decimal("0"),
        )
    )
    mix_effect_days = _q2(dso_after_mix - q1_dso)

    # 2. Contractual terms effect: Q2 weights * (Q2 terms - Q1 terms)
    terms_effect_days = _q2(
        sum(
            (
                _d(q2_segs[k]["sales_share"])
                * (_d(q2_segs[k]["contract_terms_days"]) - _d(q1_segs[k]["contract_terms_days"]))
                for k in q1_segs
            ),
            Decimal("0"),
        )
    )

    # 3. Genuine collections/delinquency execution effect: Q2 weights * (Q2 delinq - Q1 delinq)
    process_exec_days = _q2(
        sum(
            (
                _d(q2_segs[k]["sales_share"])
                * (_d(q2_segs[k]["delinquency_days"]) - _d(q1_segs[k]["delinquency_days"]))
                for k in q1_segs
            ),
            Decimal("0"),
        )
    )

    reconciles_exact = (mix_effect_days + terms_effect_days + process_exec_days) == total_dso_change

    # Convert DSO day reductions into working-capital cash bridge at Q2 daily credit sales
    mix_cash_usd = _q2(-mix_effect_days * q2_daily_sales)
    terms_cash_usd = _q2(-terms_effect_days * q2_daily_sales)
    ai_process_cash_usd = _q2(-process_exec_days * q2_daily_sales)
    total_gross_ar_reduction_usd = _q2(-total_dso_change * q2_daily_sales)
    claimed_usd = _q2(_d(fx["naive_dashboard_claim"]["claimed_ai_cash_released_usd"]))
    overstatement_usd = _q2(claimed_usd - ai_process_cash_usd)

    # Exact Cash Conversion Cycle (CCC = DIO + DSO - DPO) using proper COGS vs Credit Sales denominators
    q1_daily_cogs = _d(q1["cogs_usd"]) / days
    q2_daily_cogs = _d(q2["cogs_usd"]) / days

    q1_dio = _q2(_d(q1["ending_inventory_usd"]) / q1_daily_cogs)
    q1_dpo = _q2(_d(q1["ending_ap_usd"]) / q1_daily_cogs)
    q1_ccc = _q2(q1_dio + q1_dso - q1_dpo)

    q2_dio = _q2(_d(q2["ending_inventory_usd"]) / q2_daily_cogs)
    q2_dpo = _q2(_d(q2["ending_ap_usd"]) / q2_daily_cogs)
    q2_ccc = _q2(q2_dio + q2_dso - q2_dpo)

    # Process-speed counterexample: internal matching 2 days faster when customer pays strictly on Net due date
    speedup_cash_released = Decimal("0.00") if fx["naive_dashboard_claim"]["customer_pays_strictly_on_due_date"] else None

    report = {
        "lab": "chapter23_working_capital_decomposition",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": fx["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "dso_bridge": {
            "q1_dso_days": str(q1_dso),
            "q2_dso_days": str(q2_dso),
            "total_dso_change_days": str(total_dso_change),
            "customer_mix_effect_days": str(mix_effect_days),
            "contract_terms_effect_days": str(terms_effect_days),
            "genuine_collections_execution_effect_days": str(process_exec_days),
            "decomposition_reconciles_exact": reconciles_exact,
        },
        "cash_attribution_usd": {
            "q2_daily_credit_sales_usd": str(_q2(q2_daily_sales)),
            "total_dso_working_capital_shift_usd": str(total_gross_ar_reduction_usd),
            "customer_mix_shift_not_ai_usd": str(mix_cash_usd),
            "commercial_terms_shift_not_ai_usd": str(terms_cash_usd),
            "attributable_ai_collections_cash_usd": str(ai_process_cash_usd),
            "naive_dashboard_claim_usd": str(claimed_usd),
            "dashboard_overstatement_usd": str(overstatement_usd),
            "internal_matching_speedup_cash_released_usd": str(speedup_cash_released),
        },
        "ccc_metrics": {
            "q1": {"dio_days": str(q1_dio), "dso_days": str(q1_dso), "dpo_days": str(q1_dpo), "ccc_days": str(q1_ccc)},
            "q2": {"dio_days": str(q2_dio), "dso_days": str(q2_dso), "dpo_days": str(q2_dpo), "ccc_days": str(q2_ccc)},
            "ccc_change_days": str(_q2(q2_ccc - q1_ccc)),
        },
        "posting_authority_granted": False,
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter23_lab()
    print(json.dumps(res["cash_attribution_usd"], indent=2))
