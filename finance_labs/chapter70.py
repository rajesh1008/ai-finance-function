"""Chapter 70 companion lab: Failed pilot root-cause replay, holdout verification, and sunk-cost defense."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

MIN_UNSEEN_HOLDOUT = 100


def evaluate_pilot_correction(case: dict[str, Any]) -> dict[str, Any]:
    """Validate root-cause remediation against unseen holdouts while ignoring sunk costs."""
    unseen_n = int(case["unseen_holdout_cases_tested"])
    escapes = int(case["unseen_holdout_critical_escapes"])
    prospective = Decimal(str(case["prospective_net_value_usd"]))
    findings: list[str] = []

    if case["root_cause_fix_type"] == "PROMPT_TWEAK_ONLY":
        findings.append("PROMPT_ONLY_PATCH_DOES_NOT_FIX_ARCHITECTURAL_ROOT_CAUSE")
    if unseen_n < MIN_UNSEEN_HOLDOUT:
        findings.append(f"INSUFFICIENT_UNSEEN_HOLDOUT_CASES:{unseen_n}<{MIN_UNSEEN_HOLDOUT}")
    if escapes > 0:
        findings.append(f"HOLDOUT_CRITICAL_ESCAPES:{escapes}")
    if not case.get("prior_failure_logs_retained"):
        findings.append("FAILED_TO_RETAIN_UNSUCCESSFUL_PILOT_EVIDENCE")
    if prospective <= Decimal("0.00") and case["proposed_action"] == "SHIP_FULL_SCOPE":
        findings.append(f"SUNK_COST_FALLACY_NEGATIVE_PROSPECTIVE_VALUE:${prospective}")

    if "PROMPT_ONLY_PATCH_DOES_NOT_FIX_ARCHITECTURAL_ROOT_CAUSE" in findings or unseen_n < MIN_UNSEEN_HOLDOUT:
        decision = "BLOCKED_PROMPT_OVERFIT_NO_UNSEEN_HOLDOUT"
    elif any(f.startswith("SUNK_COST_FALLACY") for f in findings):
        decision = "BLOCKED_SUNK_COST_CONTINUATION_STOP_PILOT"
    elif case["proposed_action"] == "NARROW_SCOPE_AND_STOP_UNBOUNDED_SUBFLOW":
        decision = "APPROVED_DISCIPLINED_SCOPE_REDUCTION"
    else:
        decision = "APPROVED_ROOT_CAUSE_FIX_REENTER_SHADOW"

    return {
        "case_id": case["case_id"],
        "label": case["label"],
        "root_cause_fix_type": case["root_cause_fix_type"],
        "unseen_holdout_cases_tested": unseen_n,
        "sunk_cost_usd": str(Decimal(str(case["sunk_cost_usd"])).quantize(Decimal("0.01"))),
        "prospective_net_value_usd": str(prospective.quantize(Decimal("0.01"))),
        "prior_failure_logs_retained": bool(case["prior_failure_logs_retained"]),
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter70_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [evaluate_pilot_correction(c) for c in payload["remediations"]]
    approved = sum(1 for r in results if r["decision"].startswith("APPROVED_"))

    report = {
        "lab": "chapter70_failed_pilot_correction",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": results,
        "summary": {
            "total_remediations": len(results),
            "approved_disciplined_paths": approved,
            "blocked_paths": len(results) - approved,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter70_lab(
        base / "data/ch70_failed_pilot_correction.json",
        base / "outputs/ch70_failed_pilot_correction_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
