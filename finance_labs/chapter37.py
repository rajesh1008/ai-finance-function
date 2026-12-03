"""Chapter 37 companion lab: Unified forecast cadence, decision latency, and override governance."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch37_forecast_cadence.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch37_forecast_cadence_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_forecast_design(
    design: dict[str, Any],
    baseline_latency: Decimal,
    baseline_effort: Decimal,
) -> dict[str, Any]:
    """Evaluate operating calendar latency, retirement of shadow cycles, horizon alignment, and override logging."""
    findings: list[str] = []
    total_days = _q2(sum((Decimal(s["days"]) for s in design["steps"]), Decimal("0.00")))
    total_hours = _q2(sum((Decimal(s["hours"]) for s in design["steps"]), Decimal("0.00")))
    latency_delta = _q2(total_days - baseline_latency)
    effort_delta = _q2(total_hours - baseline_effort)
    latency_change_pct = _q2((latency_delta / baseline_latency) * Decimal("100"))

    # 1. Must retire competing shadow cycle & assign single accountable owner
    if not design.get("replaced_activity_retired", False) or not design.get("single_source_of_truth_owner"):
        findings.append(
            f"PARALLEL_SHADOW_CYCLE_ACTIVE:retired={design.get('replaced_activity_retired')},latency_delta_days={latency_delta}"
        )

    if not design.get("incentive_alignment_signed", False):
        findings.append("INCENTIVE_AND_APPROVAL_PROCESS_NOT_ALIGNED")

    # 2. Planning horizon vs model horizon compatibility (model horizon must cover decision horizon)
    if design["model_horizon_days"] < design["decision_horizon_days"]:
        findings.append(
            f"PLANNING_HORIZON_MISMATCH:model={design['model_horizon_days']}d<decision={design['decision_horizon_days']}d"
        )

    # 3. Override governance (every manual override must have reason code + named approver for FVA tracking)
    unlogged_overrides = 0
    for ovr in design.get("overrides", []):
        if not ovr.get("reason_code") or not ovr.get("approved_by"):
            unlogged_overrides += 1
            findings.append(f"UNAUDITED_FORECAST_OVERRIDE:{ovr['override_id']}:delta_musd={ovr['delta_musd']}")

    if any(f.startswith("PARALLEL_SHADOW_CYCLE_ACTIVE") for f in findings):
        decision = "BLOCKED_UNOWNED_PARALLEL_FORECAST_CYCLE"
    elif any(f.startswith("PLANNING_HORIZON_MISMATCH") for f in findings):
        decision = "BLOCKED_PLANNING_HORIZON_MISMATCH"
    elif unlogged_overrides > 0:
        decision = "BLOCKED_UNAUDITED_FORECAST_OVERRIDE"
    elif findings:
        decision = "BLOCKED_GOVERNANCE_REQUIREMENT_MISSING"
    else:
        decision = "APPROVED_UNIFIED_FORECAST_CADENCE"

    return {
        "design_id": design["design_id"],
        "label": design["label"],
        "decision": decision,
        "total_decision_latency_days": str(total_days),
        "latency_delta_vs_baseline_days": str(latency_delta),
        "latency_change_pct": str(latency_change_pct),
        "total_effort_hours": str(total_hours),
        "effort_delta_vs_baseline_hours": str(effort_delta),
        "unlogged_override_count": unlogged_overrides,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter37_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    base_lat = Decimal(payload["baseline_legacy_latency_days"])
    base_eff = Decimal(payload["baseline_legacy_effort_hours"])
    results = [evaluate_forecast_design(d, base_lat, base_eff) for d in payload["designs"]]
    summary = {
        "total_designs": len(results),
        "approved_unified": sum(1 for r in results if r["decision"] == "APPROVED_UNIFIED_FORECAST_CADENCE"),
        "blocked_designs": sum(1 for r in results if r["decision"] != "APPROVED_UNIFIED_FORECAST_CADENCE"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter37_forecast_operating_cadence",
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
    res = run_chapter37_lab()
    print(json.dumps(res["summary"], indent=2))
