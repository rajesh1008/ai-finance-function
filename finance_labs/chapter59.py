"""Chapter 59 companion lab: Vendor portability and audit-replay round-trip verification."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

MIN_MODEL_CHANGE_NOTICE_DAYS = 30
MAX_EXIT_TO_ANNUAL_RATIO = Decimal("1.00")
REQUIRED_AUDIT_FIELDS = (
    "record_id",
    "entity_id",
    "amount_usd",
    "approver_id",
    "evidence_sha256",
    "model_version_pin",
    "policy_version",
)


def evaluate_vendor_portability(
    vendor: dict[str, Any], source_records: list[dict[str, Any]]
) -> dict[str, Any]:
    """Run an export/import round-trip check comparing semantic fields and audit references."""
    source_by_id = {r["record_id"]: r for r in source_records}
    exported_by_id = {r["record_id"]: r for r in vendor.get("exported_records", [])}

    missing_audit_fields = 0
    semantic_mismatches = 0
    for rec_id, src in source_by_id.items():
        exp = exported_by_id.get(rec_id)
        if exp is None:
            semantic_mismatches += 1
            continue
        for field in REQUIRED_AUDIT_FIELDS:
            if exp.get(field) in (None, ""):
                missing_audit_fields += 1
            elif field == "amount_usd":
                if Decimal(str(exp[field])) != Decimal(str(src[field])) or str(exp[field]) != str(src[field]):
                    semantic_mismatches += 1
            elif exp[field] != src[field]:
                semantic_mismatches += 1

    annual_sub = Decimal(str(vendor["annual_subscription_usd"]))
    exit_cost = Decimal(str(vendor["estimated_exit_migration_cost_usd"]))
    exit_ratio = (exit_cost / annual_sub).quantize(Decimal("0.01"))
    notice_days = int(vendor["model_change_notice_days"])

    findings: list[str] = []
    if vendor.get("export_format") != "OPEN_JSONL":
        findings.append(f"NON_PORTABLE_EXPORT_FORMAT:{vendor.get('export_format')}")
    if missing_audit_fields > 0:
        findings.append(f"MISSING_AUDIT_REPLAY_FIELDS:{missing_audit_fields}")
    if semantic_mismatches > 0:
        findings.append(f"ROUND_TRIP_SEMANTIC_OR_HASH_MISMATCH:{semantic_mismatches}")
    if notice_days < MIN_MODEL_CHANGE_NOTICE_DAYS:
        findings.append(f"INSUFFICIENT_MODEL_CHANGE_NOTICE:{notice_days}d<{MIN_MODEL_CHANGE_NOTICE_DAYS}d")
    if not vendor.get("pricing_cap_defined"):
        findings.append("MISSING_CONTRACTUAL_PRICING_CAP")
    if exit_ratio > MAX_EXIT_TO_ANNUAL_RATIO:
        findings.append(f"EXCESSIVE_EXIT_LOCKIN_COST:{exit_ratio}x_annual_sub")

    if missing_audit_fields > 0 or vendor.get("export_format") != "OPEN_JSONL":
        decision = "REJECTED_CANNOT_EXPORT_AUDIT_REPLAY_EVIDENCE"
    elif semantic_mismatches > 0:
        decision = "REJECTED_ROUND_TRIP_FIDELITY_FAILURE"
    elif findings:
        decision = "REJECTED_ADVERSE_CHANGE_OR_LOCKIN_RISK"
    else:
        decision = "APPROVED_PORTABLE_VENDOR_SHORTLIST"

    return {
        "vendor_id": vendor["vendor_id"],
        "name": vendor["name"],
        "annual_subscription_usd": str(annual_sub),
        "estimated_exit_migration_cost_usd": str(exit_cost),
        "exit_to_annual_ratio": str(exit_ratio),
        "model_change_notice_days": notice_days,
        "export_format": vendor["export_format"],
        "missing_audit_fields": missing_audit_fields,
        "semantic_mismatches": semantic_mismatches,
        "round_trip_verified": missing_audit_fields == 0 and semantic_mismatches == 0,
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter59_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [
        evaluate_vendor_portability(v, payload["source_records"]) for v in payload["vendors"]
    ]
    approved = sum(1 for r in results if r["decision"] == "APPROVED_PORTABLE_VENDOR_SHORTLIST")
    rejected = len(results) - approved

    report = {
        "lab": "chapter59_vendor_portability_roundtrip",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": results,
        "summary": {
            "total_vendors_evaluated": len(results),
            "approved_portable_vendors": approved,
            "rejected_vendors": rejected,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter59_lab(
        base / "data/ch59_vendor_portability.json",
        base / "outputs/ch59_vendor_portability_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
