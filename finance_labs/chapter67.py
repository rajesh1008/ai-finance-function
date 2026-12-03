"""Chapter 67 companion lab: Small finance team proportional controls & minimum viable operation."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def evaluate_small_team_setup(setup: dict[str, Any]) -> dict[str, Any]:
    """Ensure simplification cuts operational complexity without erasing compensating review or reconciliation."""
    findings: list[str] = []
    req_hrs = int(setup["required_maintenance_hours_monthly"])
    avail_hrs = int(setup["available_tech_hours_monthly"])

    if req_hrs > avail_hrs or setup["platform_complexity"] == "CUSTOM_MULTI_AGENT_ENTERPRISE":
        findings.append(f"UNMAINTAINABLE_COMPLEXITY_FOR_SMALL_TEAM:{req_hrs}h>{avail_hrs}h")
    if not setup.get("independent_owner_bank_review"):
        findings.append("ERASED_INDEPENDENT_COMPENSATING_REVIEW")
    if not setup.get("evidence_folder_retained"):
        findings.append("MISSING_SOURCE_EVIDENCE_ARCHIVE")
    if not setup.get("final_state_bank_recon_weekly"):
        findings.append("MISSING_FINAL_STATE_BANK_RECONCILIATION")

    if any(f.startswith("UNMAINTAINABLE") for f in findings):
        decision = "BLOCKED_UNMAINTAINABLE_ENTERPRISE_OVERBUILD"
    elif "ERASED_INDEPENDENT_COMPENSATING_REVIEW" in findings:
        decision = "BLOCKED_MISSING_COMPENSATING_CONTROL"
    elif findings:
        decision = "BLOCKED_EVIDENCE_OR_RECONCILIATION_GAP"
    else:
        decision = "APPROVED_MINIMUM_VIABLE_CONTROLLED_OPERATION"

    return {
        "setup_id": setup["setup_id"],
        "label": setup["label"],
        "platform_complexity": setup["platform_complexity"],
        "maintenance_hours_ratio": f"{req_hrs}/{avail_hrs}",
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter67_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [evaluate_small_team_setup(s) for s in payload["setups"]]
    approved = sum(1 for r in results if r["decision"] == "APPROVED_MINIMUM_VIABLE_CONTROLLED_OPERATION")

    report = {
        "lab": "chapter67_small_finance_team",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "team_headcount": payload["team_headcount"],
        "monthly_invoices": payload["monthly_invoices"],
        "results": results,
        "summary": {
            "total_setups": len(results),
            "approved_setups": approved,
            "blocked_setups": len(results) - approved,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter67_lab(
        base / "data/ch67_small_finance_team.json",
        base / "outputs/ch67_small_finance_team_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
