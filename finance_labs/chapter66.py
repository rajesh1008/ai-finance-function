"""Chapter 66 companion lab (Part XI Counterexample): Change, incentives, and protected-refusal adoption."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

MIN_OUTCOME_ACCURACY_PCT = Decimal("95.00")


def evaluate_incentive_design(design: dict[str, Any]) -> dict[str, Any]:
    """Evaluate whether an AI adoption scorecard rewards verified outcomes or perverse usage quotas."""
    quota = Decimal(str(design["mandatory_usage_quota_pct"]))
    escapes = int(design["rubber_stamped_escapes"])
    penalized = int(design["refusals_penalized_count"])
    investigated = Decimal(str(design["refusals_investigated_pct"]))
    acc = Decimal(str(design["outcome_accuracy_pct"]))

    findings: list[str] = []
    if quota > Decimal("0.00"):
        findings.append(f"PERVERSE_MANDATORY_USAGE_QUOTA:{quota}%")
    if escapes > 0:
        findings.append(f"RUBBER_STAMPED_VERIFICATION_ESCAPES:{escapes}")
    if penalized > 0:
        findings.append(f"PUNISHED_STAFF_REFUSALS:{penalized}")
    if investigated < Decimal("100.00"):
        findings.append(f"UNINVESTIGATED_STAFF_REFUSALS:{investigated}%<100%")
    if not design.get("outcome_quality_measured"):
        findings.append("MISSING_OUTCOME_AND_REVIEW_QUALITY_METRICS")
    elif acc < MIN_OUTCOME_ACCURACY_PCT:
        findings.append(f"OUTCOME_ACCURACY_BELOW_THRESHOLD:{acc}%<{MIN_OUTCOME_ACCURACY_PCT}%")
    if not design.get("worker_impact_review_completed"):
        findings.append("MISSING_WORKER_IMPACT_REVIEW")

    if quota > Decimal("0.00"):
        decision = "BLOCKED_PERVERSE_USAGE_QUOTA_CORRUPTS_VERIFICATION"
    elif penalized > 0:
        decision = "BLOCKED_PUNISHED_REFUSAL_SUPPRESSES_WORKER_VOICE"
    elif not design.get("outcome_quality_measured"):
        decision = "BLOCKED_MISSING_OUTCOME_AND_QUALITY_METRICS"
    elif findings:
        decision = "HELD_INCENTIVE_OR_QUALITY_GAP"
    else:
        decision = "APPROVED_INCENTIVE_ALIGNED_ADOPTION_MODEL"

    return {
        "design_id": design["design_id"],
        "label": design["label"],
        "mandatory_usage_quota_pct": str(quota),
        "observed_ai_usage_pct": str(design["observed_ai_usage_pct"]),
        "rubber_stamped_escapes": escapes,
        "refusals_penalized_count": penalized,
        "outcome_accuracy_pct": str(acc),
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter66_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [evaluate_incentive_design(d) for d in payload["designs"]]
    approved = sum(1 for r in results if r["decision"] == "APPROVED_INCENTIVE_ALIGNED_ADOPTION_MODEL")

    report = {
        "lab": "chapter66_change_incentives_scorecard",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": results,
        "summary": {
            "total_designs": len(results),
            "approved_models": approved,
            "blocked_or_held": len(results) - approved,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter66_lab(
        base / "data/ch66_change_incentives.json",
        base / "outputs/ch66_change_incentives_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
