"""Chapter 32: Semantic metric catalog, version-change bridge, and definition-drift lab.

Prevents stitching old (`v1`) and new (`v2`) KPI formulas under one chart title (`MET-3201`),
recomputes comparable historical series with an exact dollar/bps definition bridge (`MET-3202`),
blocks unowned/unversioned ad-hoc KPIs (`MET-3203`), and enforces mandatory US GAAP
reconciliation links on Non-GAAP metrics (`MET-3204`).
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

Q2 = Decimal("0.01")


def _q2(v: Decimal) -> Decimal:
    return v.quantize(Q2, rounding=ROUND_HALF_UP)


def compute_cm(period_data: dict[str, Any], version: str) -> tuple[Decimal, Decimal]:
    rev = Decimal(period_data["revenue_usd"])
    dml = Decimal(period_data["direct_material_labor_usd"])
    frt = Decimal(period_data["variable_field_freight_usd"])
    if version == "v1":
        cm_usd = rev - dml
    elif version == "v2":
        cm_usd = rev - dml - frt
    else:
        raise ValueError(f"UNKNOWN_FORMULA_VERSION:{version}")
    cm_pct = _q2((cm_usd / rev) * Decimal("100"))
    return _q2(cm_usd), cm_pct


def evaluate_metric_request(req: dict[str, Any], periods: dict[str, Any]) -> dict[str, Any]:
    cid = req["case_id"]
    versions = {pt["formula_version"] for pt in req["series"]}

    # 1. Owner and formula version mandatory
    if not req.get("owner_role") or None in versions:
        return {
            "case_id": cid,
            "metric_name": req["metric_name"],
            "decision": "BLOCKED_UNOWNED_OR_UNVERSIONED_METRIC",
            "posting_authority_granted": False,
            "findings": ["METRIC_MISSING_OWNER_OR_VERSION"],
        }

    # 2. Non-GAAP reconciliation link mandatory
    if req.get("is_non_gaap") and not req.get("gaap_reconciliation_id"):
        return {
            "case_id": cid,
            "metric_name": req["metric_name"],
            "decision": "BLOCKED_NON_GAAP_MISSING_GAAP_RECONCILIATION",
            "posting_authority_granted": False,
            "findings": ["NON_GAAP_REQUIRES_US_GAAP_BRIDGE"],
        }

    # 3. Mixed formula versions on same chart series blocked (Chapter 32 failure case!)
    computed_points = []
    for pt in req["series"]:
        cm_usd, cm_pct = compute_cm(periods[pt["period"]], pt["formula_version"])
        computed_points.append({
            "period": pt["period"],
            "formula_version": pt["formula_version"],
            "value_usd": str(cm_usd),
            "margin_pct": str(cm_pct),
        })

    if len(versions) > 1:
        apparent_delta_pct = Decimal(computed_points[-1]["margin_pct"]) - Decimal(computed_points[0]["margin_pct"])
        _, q2_v2_pct = compute_cm(periods["2026-Q2"], "v2")
        _, q3_v2_pct = compute_cm(periods["2026-Q3"], "v2")
        true_like_for_like_delta_pct = q3_v2_pct - q2_v2_pct
        return {
            "case_id": cid,
            "metric_name": req["metric_name"],
            "decision": "BLOCKED_MIXED_METRIC_DEFINITION_VERSIONS",
            "apparent_distorted_delta_pct": str(apparent_delta_pct),
            "true_like_for_like_v2_delta_pct": str(true_like_for_like_delta_pct),
            "series": computed_points,
            "posting_authority_granted": False,
            "findings": [
                f"DEFINITION_DRIFT_CONCEALED:versions={sorted(versions)},"
                f"fake_delta={apparent_delta_pct}%,true_v2_delta={true_like_for_like_delta_pct}%"
            ],
        }

    # 4. Consistent recomputed v2 comparable series + explicit v1->v2 bridge
    q2_v1_usd, q2_v1_pct = compute_cm(periods["2026-Q2"], "v1")
    q2_v2_usd, q2_v2_pct = compute_cm(periods["2026-Q2"], "v2")
    delta_v2_pct = Decimal(computed_points[-1]["margin_pct"]) - Decimal(computed_points[0]["margin_pct"])
    return {
        "case_id": cid,
        "metric_name": req["metric_name"],
        "decision": "RECOMPUTED_COMPARABLE_SERIES_WITH_BRIDGE",
        "series": computed_points,
        "comparable_q2_to_q3_delta_pct": str(delta_v2_pct),
        "v1_to_v2_restatement_bridge": {
            "q2_v1_usd": str(q2_v1_usd),
            "q2_v1_pct": str(q2_v1_pct),
            "q2_v2_usd": str(q2_v2_usd),
            "q2_v2_pct": str(q2_v2_pct),
            "definition_shift_usd": str(q2_v2_usd - q2_v1_usd),
            "definition_shift_pct": str(q2_v2_pct - q2_v1_pct),
        },
        "posting_authority_granted": False,
        "findings": [],
    }


def run_chapter32_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch32_metric_catalog.json")
    out_file = output_path or (base / "outputs" / "ch32_metric_catalog_results.json")

    raw_bytes = data_file.read_bytes()
    fx = json.loads(raw_bytes.decode("utf-8"))
    results = [evaluate_metric_request(r, fx["periods"]) for r in fx["chart_requests"]]

    report = {
        "lab": "chapter32_semantic_metric_catalog",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": fx["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "results": results,
        "summary": {
            "total_cases": len(results),
            "blocked_governance_violations": sum(1 for r in results if r["decision"].startswith("BLOCKED_")),
            "recomputed_comparable_clean": sum(
                1 for r in results if r["decision"] == "RECOMPUTED_COMPARABLE_SERIES_WITH_BRIDGE"
            ),
            "posting_authority_granted_count": 0,
        },
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter32_lab()
    print(json.dumps(res["summary"], indent=2))
