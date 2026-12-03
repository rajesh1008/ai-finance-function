"""Chapter 26: Accruals, loss contingencies, estimation uncertainty, and hindsight-separation lab.

Enforces transparent range & assumption registers:
1. Blocks false precision when an AI selects a single point from a broad range without
   disclosing the uncertainty spread (`EST-2601`), contrasting US GAAP ASC 450-20
   minimum-of-range accrual ($95,000) vs IFRS IAS 37 midpoint ($117,500).
2. Routes REASONABLY_POSSIBLE loss contingencies to disclosure-only ($0 accrual, `EST-2602`).
3. Preserves sensitivity spreads (`low`, `best`, `high`) on evidenced estimates (`EST-2603`).
4. Separates ASC 855 Type 1 Recognized Subsequent Events (`EST-2604` -> Q3 update) from
   Type 2 Non-Recognized Subsequent Events (`EST-2605` -> Q4 only, no Q3 hindsight).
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
    return Decimal(str(v)).quantize(Q2, rounding=ROUND_HALF_UP)


def evaluate_estimate_case(case: dict[str, Any]) -> dict[str, Any]:
    case_id = case["case_id"]
    low = _d(case["range_low_usd"])
    high = _d(case["range_high_usd"])
    spread = high - low
    midpoint = ((low + high) / Decimal("2")).quantize(Q2, rounding=ROUND_HALF_UP)
    best = _d(case["single_best_estimate_usd"]) if case["single_best_estimate_usd"] is not None else None
    findings: list[str] = []

    # 1. Subsequent-event hindsight separation (ASC 855)
    if case["item_type"] == "SUBSEQUENT_EVENT":
        if case["condition_existed_at_close"]:
            return {
                "case_id": case_id,
                "decision": "UPDATE_Q3_ESTIMATE_TYPE1_SUBSEQUENT_EVENT",
                "target_period": "2026-09",
                "us_gaap_accrual_candidate_usd": str(best),
                "ifrs_ias37_comparison_usd": str(best),
                "additional_disclosed_exposure_usd": "0.00",
                "assumption_version": case["assumption_version"],
                "posting_authority_granted": False,
                "findings": ["TYPE1_RECOGNIZED_SUBSEQUENT_EVENT:updates_Q3_with_versioned_trail"],
            }
        return {
            "case_id": case_id,
            "decision": "BLOCKED_HINDSIGHT_IN_Q3_RECORD_IN_Q4_DISCLOSE_ONLY",
            "target_period": "2026-10",
            "us_gaap_accrual_candidate_usd": "0.00",
            "ifrs_ias37_comparison_usd": "0.00",
            "additional_disclosed_exposure_usd": str(high),
            "assumption_version": case["assumption_version"],
            "posting_authority_granted": False,
            "findings": ["TYPE2_NON_RECOGNIZED_SUBSEQUENT_EVENT:arose_after_close_date_Q4_only"],
        }

    # 2. Reasonably possible / remote loss contingencies -> $0 accrual, disclose range
    if case["likelihood"] == "REASONABLY_POSSIBLE":
        return {
            "case_id": case_id,
            "decision": "DISCLOSE_ONLY_ZERO_ACCRUAL",
            "target_period": "2026-09",
            "us_gaap_accrual_candidate_usd": "0.00",
            "ifrs_ias37_comparison_usd": "0.00",
            "additional_disclosed_exposure_usd": str(high),
            "range_low_usd": str(low),
            "range_high_usd": str(high),
            "assumption_version": case["assumption_version"],
            "posting_authority_granted": False,
            "findings": [f"ASC450_REASONABLY_POSSIBLE:disclose_range_{low}_to_{high}"],
        }

    # 3. Concealed-range false-precision check (Chapter 26 failure case!)
    if spread > Decimal("0.00") and best is None and not case["ai_disclosed_range"]:
        findings.append(
            f"FALSE_PRECISION_CONCEALED_RANGE:ai_point={case['ai_proposed_point_usd']},"
            f"true_range=[{low},{high}],spread={spread}"
        )
        return {
            "case_id": case_id,
            "decision": "BLOCKED_FALSE_PRECISION_STAGE_US_GAAP_MIN_WITH_RANGE",
            "target_period": "2026-09",
            "us_gaap_accrual_candidate_usd": str(low),
            "ifrs_ias37_comparison_usd": str(midpoint),
            "additional_disclosed_exposure_usd": str(spread),
            "range_low_usd": str(low),
            "range_high_usd": str(high),
            "assumption_version": case["assumption_version"],
            "posting_authority_granted": False,
            "findings": findings,
        }

    # 4. Evidenced single best estimate inside disclosed sensitivity range
    return {
        "case_id": case_id,
        "decision": "ACCRUAL_CANDIDATE_WITH_SENSITIVITY_REGISTER",
        "target_period": "2026-09",
        "us_gaap_accrual_candidate_usd": str(best if best is not None else low),
        "ifrs_ias37_comparison_usd": str(best if best is not None else midpoint),
        "additional_disclosed_exposure_usd": str(high - (best if best is not None else low)),
        "range_low_usd": str(low),
        "range_high_usd": str(high),
        "assumption_version": case["assumption_version"],
        "posting_authority_granted": False,
        "findings": [],
    }


def run_chapter26_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch26_estimates_contingencies.json")
    out_file = output_path or (base / "outputs" / "ch26_estimates_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    results = [evaluate_estimate_case(c) for c in fixture["cases"]]

    summary = {
        "total_cases": len(results),
        "false_precision_blocked": sum(
            1 for r in results if r["decision"] == "BLOCKED_FALSE_PRECISION_STAGE_US_GAAP_MIN_WITH_RANGE"
        ),
        "hindsight_q3_blocked": sum(
            1 for r in results if r["decision"] == "BLOCKED_HINDSIGHT_IN_Q3_RECORD_IN_Q4_DISCLOSE_ONLY"
        ),
        "total_q3_us_gaap_accrual_candidates_usd": str(
            sum(
                (Decimal(r["us_gaap_accrual_candidate_usd"]) for r in results if r["target_period"] == "2026-09"),
                Decimal("0.00"),
            )
        ),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }

    report = {
        "lab": "chapter26_estimates_and_contingencies",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": fixture["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "results": results,
        "summary": summary,
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter26_lab()
    print(json.dumps(res["summary"], indent=2))
