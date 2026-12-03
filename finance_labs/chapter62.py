"""Chapter 62 companion lab: Jurisdiction-aware shared-services routing & international comparisons."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_PACK_BY_COUNTRY = {
    "US": "US_DOMESTIC_GAAP_ICFR",
    "IN": "INDIA_INDAS_GST_DPDP",
    "DE": "EU_IFRS_LOCAL_STATUTORY",
}


def evaluate_cross_border_route(req: dict[str, Any]) -> dict[str, Any]:
    """Route a shared-services workflow strictly by entity country, accounting basis, and verified transfer clearance."""
    country = req["entity_country"]
    pack = req["requested_policy_pack"]
    expected_pack = VALID_PACK_BY_COUNTRY.get(country, "UNMAPPED_JURISDICTION")
    findings: list[str] = []

    if pack != expected_pack:
        if country == "US" and pack.startswith("INDIA"):
            findings.append("FOREIGN_POLICY_MISAPPLIED_TO_US_DOMESTIC_RECORD")
        elif country != "US" and pack.startswith("US_PCAOB"):
            findings.append("US_AUDIT_EXPECTATION_MISAPPLIED_AS_FOREIGN_STATUTORY_DUTY")
        else:
            findings.append(f"JURISDICTION_POLICY_MISMATCH:expected={expected_pack},got={pack}")

    if req.get("cross_border_pii_transfer"):
        if not req.get("dpdp_commencement_verified"):
            findings.append("UNVERIFIED_STAGGERED_PRIVACY_COMMENCEMENT")
        if not req.get("local_counsel_signoff"):
            findings.append("MISSING_LOCAL_COUNSEL_TRANSFER_SIGNOFF")

    if any("MISAPPLIED" in f or "MISMATCH" in f for f in findings):
        decision = "BLOCKED_JURISDICTION_CONFLATION_ERROR"
    elif findings:
        decision = "HELD_UNRESOLVED_CROSS_BORDER_DECISION"
    elif country == "US":
        decision = "ROUTED_US_DOMESTIC_BASELINE"
    else:
        decision = "ROUTED_EXPLICIT_FOREIGN_ENTITY_PACK"

    return {
        "request_id": req["request_id"],
        "label": req["label"],
        "entity_id": req["entity_id"],
        "entity_country": country,
        "accounting_basis": req["accounting_basis"],
        "requested_policy_pack": pack,
        "expected_policy_pack": expected_pack,
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter62_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [evaluate_cross_border_route(r) for r in payload["routing_requests"]]
    routed = sum(1 for r in results if r["decision"].startswith("ROUTED_"))
    blocked_or_held = len(results) - routed

    report = {
        "lab": "chapter62_cross_border_routing",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "evaluation_date": payload["evaluation_date"],
        "results": results,
        "summary": {
            "total_requests": len(results),
            "routed_cleanly": routed,
            "blocked_or_held": blocked_or_held,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter62_lab(
        base / "data/ch62_cross_border_routing.json",
        base / "outputs/ch62_cross_border_routing_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
