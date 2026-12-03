"""Chapter 64 companion lab: The Apprenticeship Ledger competency & anti-atrophy verifier."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

MIN_EXCEPTION_ROTATIONS = 4
MIN_BLIND_SCORE_PCT = Decimal("80.00")


def evaluate_apprenticeship(record: dict[str, Any]) -> dict[str, Any]:
    """Verify deliberate exception practice, blind no-model judgment, and non-surveillance ethics."""
    rotations = int(record["exception_rotations_completed"])
    blind_pct = Decimal(str(record["blind_no_model_score_pct"]))
    caught = int(record["planted_ai_errors_caught"])
    total_planted = int(record["planted_ai_errors_total"])

    findings: list[str] = []
    if record.get("uses_activity_surveillance"):
        findings.append("PROHIBITED_ACTIVITY_SURVEILLANCE_METRIC")
    if rotations < MIN_EXCEPTION_ROTATIONS:
        findings.append(f"INSUFFICIENT_EXCEPTION_ROTATIONS:{rotations}<{MIN_EXCEPTION_ROTATIONS}")
    if blind_pct < MIN_BLIND_SCORE_PCT:
        findings.append(f"SKILL_ATROPHY_BLIND_SCORE_BELOW_THRESHOLD:{blind_pct}%<{MIN_BLIND_SCORE_PCT}%")
    if caught < total_planted:
        findings.append(f"FAILED_AI_CHALLENGE_EXERCISE:{caught}/{total_planted}_defects_caught")
    if not record.get("named_senior_reviewer"):
        findings.append("MISSING_NAMED_SENIOR_REVIEWER")

    if record.get("uses_activity_surveillance") or blind_pct < MIN_BLIND_SCORE_PCT:
        decision = "BLOCKED_SKILL_ATROPHY_OR_SURVEILLANCE_METRIC"
    elif caught < total_planted:
        decision = "BLOCKED_FAILED_AI_CHALLENGE_EXERCISE"
    elif not record.get("named_senior_reviewer") or rotations < MIN_EXCEPTION_ROTATIONS:
        decision = "HELD_MISSING_COACHING_OR_ROTATION"
    else:
        decision = "COMPETENCY_VERIFIED_ADVANCE_TIER"

    return {
        "assessment_id": record["assessment_id"],
        "analyst_name": record["analyst_name"],
        "label": record["label"],
        "exception_rotations_completed": rotations,
        "blind_no_model_score_pct": str(blind_pct),
        "planted_ai_errors_caught": f"{caught}/{total_planted}",
        "named_senior_reviewer": record.get("named_senior_reviewer"),
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter64_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [evaluate_apprenticeship(a) for a in payload["assessments"]]
    verified = sum(1 for r in results if r["decision"] == "COMPETENCY_VERIFIED_ADVANCE_TIER")

    report = {
        "lab": "chapter64_apprenticeship_ledger",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": results,
        "summary": {
            "total_assessments": len(results),
            "competency_verified": verified,
            "blocked_or_held": len(results) - verified,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter64_lab(
        base / "data/ch64_apprenticeship_ledger.json",
        base / "outputs/ch64_apprenticeship_ledger_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
