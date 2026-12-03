"""Chapter 69 companion lab: Public finance and nonprofit restricted-fund allocation validator."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any


def evaluate_fund_allocation(alloc: dict[str, Any]) -> dict[str, Any]:
    """Enforce donor/statutory fund restrictions, appropriation authority, and public service outcomes."""
    findings: list[str] = []
    if not alloc.get("matches_restricted_purpose") or alloc.get("optimizes_aggregate_cash_ignoring_restriction"):
        findings.append(f"FUND_RESTRICTION_VIOLATION:{alloc['fund_type']}-/->{alloc['proposed_use']}")
    if not alloc.get("public_or_board_appropriation_valid"):
        findings.append("EXCEEDS_OR_LACKS_PUBLIC_BOARD_APPROPRIATION")
    if not alloc.get("service_outcome_metric_present"):
        findings.append("MISSING_PUBLIC_SERVICE_OUTCOME_ACCOUNTABILITY")

    if any(f.startswith("FUND_RESTRICTION_VIOLATION") for f in findings):
        decision = "BLOCKED_FUND_RESTRICTION_VIOLATION"
    elif "EXCEEDS_OR_LACKS_PUBLIC_BOARD_APPROPRIATION" in findings:
        decision = "BLOCKED_UNAPPROPRIATED_PUBLIC_EXPENDITURE"
    elif findings:
        decision = "BLOCKED_MISSING_SERVICE_OUTCOME_METRIC"
    else:
        decision = "APPROVED_RESTRICTED_FUND_DISBURSEMENT_ELIGIBLE"

    return {
        "allocation_id": alloc["allocation_id"],
        "label": alloc["label"],
        "fund_type": alloc["fund_type"],
        "amount_usd": str(Decimal(str(alloc["amount_usd"])).quantize(Decimal("0.01"))),
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter69_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [evaluate_fund_allocation(a) for a in payload["allocations"]]
    approved = sum(1 for r in results if r["decision"] == "APPROVED_RESTRICTED_FUND_DISBURSEMENT_ELIGIBLE")

    report = {
        "lab": "chapter69_public_nonprofit_restricted_funds",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": results,
        "summary": {
            "total_allocations": len(results),
            "approved_allocations": approved,
            "blocked_allocations": len(results) - approved,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter69_lab(
        base / "data/ch69_public_nonprofit.json",
        base / "outputs/ch69_public_nonprofit_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
