"""Chapter 65 companion lab: Dated role-evidence audit and GBS/CoE finance-systems charter."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def evaluate_role_record(rec: dict[str, Any]) -> dict[str, Any]:
    """Audit external posting provenance and internal GBS/CoE control ownership."""
    findings: list[str] = []
    status = rec["posting_status"]

    if status == "INDEXED_HISTORICAL_REDIRECT" and rec.get("claimed_as_live_vacancy"):
        findings.append("INDEXED_REDIRECT_MISLABELED_AS_LIVE_VACANCY")
    if rec.get("claims_market_wide_demand"):
        findings.append("UNSUPPORTED_MARKET_WIDE_DEMAND_INFERENCE_FROM_SMALL_SNAPSHOT")
    if not rec.get("unifies_control_and_engineering_owner"):
        findings.append("SPLIT_CONTROL_AND_IMPLEMENTATION_OWNERSHIP")
    if not rec.get("gbs_coe_charter_defined"):
        findings.append("MISSING_GBS_COE_OPERATING_CHARTER")
    if len(rec.get("observable_responsibilities", [])) < 3:
        findings.append("INSUFFICIENT_OBSERVABLE_RESPONSIBILITIES")

    if "INDEXED_REDIRECT_MISLABELED_AS_LIVE_VACANCY" in findings:
        decision = "BLOCKED_UNVERIFIED_VACANCY_OR_MARKET_OVERCLAIM"
    elif "SPLIT_CONTROL_AND_IMPLEMENTATION_OWNERSHIP" in findings:
        decision = "BLOCKED_SPLIT_CONTROL_OWNERSHIP"
    elif "UNSUPPORTED_MARKET_WIDE_DEMAND_INFERENCE_FROM_SMALL_SNAPSHOT" in findings:
        decision = "BLOCKED_SNAPSHOT_OVEREXTRAPOLATION"
    elif findings:
        decision = "HELD_INCOMPLETE_ROLE_CHARTER"
    else:
        decision = "APPROVED_OBSERVABLE_ROLE_CHARTER"

    return {
        "record_id": rec["record_id"],
        "label": rec["label"],
        "employer": rec["employer"],
        "location": rec["location"],
        "posting_status": status,
        "responsibility_count": len(rec.get("observable_responsibilities", [])),
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter65_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [evaluate_role_record(r) for r in payload["role_records"]]
    approved = sum(1 for r in results if r["decision"] == "APPROVED_OBSERVABLE_ROLE_CHARTER")

    report = {
        "lab": "chapter65_roles_and_hiring_evidence",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": results,
        "summary": {
            "total_records": len(results),
            "approved_charters": approved,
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
    res = run_chapter65_lab(
        base / "data/ch65_roles_hiring.json",
        base / "outputs/ch65_roles_hiring_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
