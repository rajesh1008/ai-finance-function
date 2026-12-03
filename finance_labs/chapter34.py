"""Chapter 34 companion lab: Deterministic chart-specification and visual-integrity auditor."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch34_chart_specs.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch34_chart_audit_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def audit_chart_spec(spec: dict[str, Any]) -> dict[str, Any]:
    """Audit a chart specification for unit, axis, set-semantics, period, uncertainty, and accessibility defects."""
    findings: list[str] = []
    chart_type = spec["chart_type"]
    values = [Decimal(item["value"]) for item in spec["values"]]
    displayed_sum = _q2(sum(values, Decimal("0.00")))

    # 1. Part-to-whole distortion (pie/donut on overlapping sets or sum != 100%)
    if chart_type in {"pie", "donut"}:
        if not spec.get("mutually_exclusive_categories", True):
            findings.append(f"INVALID_PART_TO_WHOLE_PIE:overlapping_sets_sum={displayed_sum}%")
        elif spec.get("expected_total") is not None and displayed_sum != _q2(Decimal(spec["expected_total"])):
            findings.append(f"PIE_TOTAL_MISMATCH:displayed={displayed_sum},expected={spec['expected_total']}")

    # 2. Mixed units on one visual
    units = spec.get("units_present", [])
    if len(set(units)) != 1:
        findings.append(f"MIXED_DATA_UNITS:units={sorted(set(units))}")

    # 3. Truncated zero baseline on bar / stacked_bar / horizontal_bar charts
    if chart_type in {"bar", "stacked_bar", "horizontal_bar"}:
        y_min = spec.get("y_axis_min")
        if y_min is None or Decimal(y_min) != Decimal("0.00"):
            findings.append(f"TRUNCATED_BAR_BASELINE:y_axis_min={y_min}")

    # 4. Mixed closed vs partial MTD/unclosed periods
    periods = spec.get("periods_present", [])
    has_closed = any("CLOSED" in p for p in periods)
    has_partial = any("PARTIAL" in p or "MTD" in p for p in periods)
    if has_closed and has_partial:
        findings.append(f"MIXED_CLOSED_AND_PARTIAL_PERIODS:periods={periods}")

    # 5. Missing categories when a part-to-whole expected_total is declared (for non-overlapping charts)
    if spec.get("mutually_exclusive_categories", True) and spec.get("expected_total") is not None:
        expected = _q2(Decimal(spec["expected_total"]))
        if displayed_sum != expected:
            gap = _q2(expected - displayed_sum)
            findings.append(f"MISSING_CATEGORY_OR_TOTAL_GAP:displayed={displayed_sum},expected={expected},missing={gap}")

    # 6. Color-independence & accessible table companion
    if not spec.get("color_independent_labels", False):
        findings.append("COLOR_ONLY_ENCODING_VIOLATION")
    if not spec.get("accessible_table_attached", False):
        findings.append("MISSING_ACCESSIBLE_TABLE_COMPANION")

    # 7. Forecast uncertainty interval check (FPP3 A016)
    if spec.get("includes_forecast", False) and not spec.get("prediction_intervals_present", False):
        findings.append("FORECAST_MISSING_PREDICTION_INTERVALS")

    # 8. OpenLineage provenance link (A005)
    if not spec.get("lineage_dataset_hash"):
        findings.append("MISSING_OPENLINEAGE_DATASET_HASH")

    if not findings:
        decision = "APPROVED_VERIFIED_CHART_SPEC"
    elif any(f.startswith("INVALID_PART_TO_WHOLE_PIE") for f in findings):
        decision = "BLOCKED_INVALID_PART_TO_WHOLE_PIE"
    elif any(f.startswith("MIXED_DATA_UNITS") for f in findings):
        decision = "BLOCKED_MIXED_DATA_UNITS"
    elif any(f.startswith("TRUNCATED_BAR_BASELINE") for f in findings):
        decision = "BLOCKED_TRUNCATED_BAR_BASELINE"
    elif any(f.startswith("MIXED_CLOSED_AND_PARTIAL_PERIODS") for f in findings):
        decision = "BLOCKED_MIXED_PERIODS_AND_INCOMPLETE_TOTAL"
    else:
        decision = "BLOCKED_ACCESSIBILITY_AND_MISSING_UNCERTAINTY"

    return {
        "chart_id": spec["chart_id"],
        "title": spec["title"],
        "chart_type": chart_type,
        "displayed_sum": str(displayed_sum),
        "decision": decision,
        "finding_count": len(findings),
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter34_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [audit_chart_spec(c) for c in payload["charts"]]
    summary = {
        "total_charts": len(results),
        "approved_clean": sum(1 for r in results if r["decision"] == "APPROVED_VERIFIED_CHART_SPEC"),
        "blocked_defective": sum(1 for r in results if r["decision"] != "APPROVED_VERIFIED_CHART_SPEC"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter34_visual_encoding_auditor",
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
    res = run_chapter34_lab()
    print(json.dumps(res["summary"], indent=2))
