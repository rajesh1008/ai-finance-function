"""Chapter 49 companion lab: Fail-closed finance model gateway, version pinning, redaction, and FinOps cost log."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch49_model_gateway.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch49_model_gateway_results.json"


def _q4(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def route_gateway_request(req: dict[str, Any], catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Enforce fail-closed routing, version pinning, PII redaction, and privacy-equivalent fallbacks."""
    findings: list[str] = []
    using_fallback = not req.get("primary_available", True)
    target_id = req["fallback_model"] if using_fallback else req["primary_model"]
    spec = catalog.get(target_id or "")

    # Gate 1: Unknown model fails closed
    if spec is None:
        findings.append(f"UNKNOWN_OR_MISSING_TARGET_MODEL:{target_id}")
        return {
            "req_id": req["req_id"],
            "label": req["label"],
            "decision": "BLOCKED_FAIL_CLOSED_UNKNOWN_MODEL",
            "selected_model": None,
            "execution_mode": "DENIED_FAIL_CLOSED",
            "estimated_cost_usd": "0.0000",
            "findings": findings,
            "posting_authority_granted": False,
        }

    # Gate 2: Mandatory redaction before egress
    if req.get("contains_pii_or_bank_ids", False) and not req.get("redaction_applied", False):
        findings.append("UNREDACTED_PII_OR_BANK_IDENTIFIERS:blocked_at_gateway_egress")
        return {
            "req_id": req["req_id"],
            "label": req["label"],
            "decision": "BLOCKED_UNREDACTED_SENSITIVE_PAYLOAD",
            "selected_model": None,
            "execution_mode": "DENIED_FAIL_CLOSED",
            "estimated_cost_usd": "0.0000",
            "findings": findings,
            "posting_authority_granted": False,
        }

    # Gate 3: Version pinning against silent model drift
    if not spec.get("pinned_version", False):
        findings.append(f"UNPINNED_ROLLING_ALIAS:{target_id}:silent_behavior_drift_risk")
        return {
            "req_id": req["req_id"],
            "label": req["label"],
            "decision": "BLOCKED_UNPINNED_MODEL_VERSION_DRIFT_RISK",
            "selected_model": None,
            "execution_mode": "DENIED_FAIL_CLOSED",
            "estimated_cost_usd": "0.0000",
            "findings": findings,
            "posting_authority_granted": False,
        }

    # Gate 4: Restricted MNPI privacy, zero-retention, and strict-schema parity (especially on fallback!)
    if req["classification"] == "RESTRICTED_MNPI":
        if (
            not spec.get("approved_for_restricted_mnpi", False)
            or not spec.get("zero_data_retention", False)
            or spec.get("trains_on_prompts", True)
            or not spec.get("strict_schema_enforced", False)
        ):
            findings.append(
                f"FALLBACK_PRIVACY_OR_SCHEMA_DOWNGRADE:{target_id}:zero_ret={spec.get('zero_data_retention')},"
                f"trains={spec.get('trains_on_prompts')},strict_schema={spec.get('strict_schema_enforced')}"
            )
            return {
                "req_id": req["req_id"],
                "label": req["label"],
                "decision": "BLOCKED_FAIL_CLOSED_FALLBACK_POLICY_VIOLATION",
                "selected_model": None,
                "execution_mode": "DENIED_FAIL_CLOSED",
                "estimated_cost_usd": "0.0000",
                "findings": findings,
                "posting_authority_granted": False,
            }

    cost_usd = _q4((Decimal(req["tokens_total"]) / Decimal("1000")) * Decimal(spec["cost_per_1k_tokens_usd"]))
    decision = "ROUTED_APPROVED_EQUIVALENT_FALLBACK" if using_fallback else "ROUTED_APPROVED_PRIMARY_PINNED"
    return {
        "req_id": req["req_id"],
        "label": req["label"],
        "decision": decision,
        "selected_model": target_id,
        "execution_mode": spec["execution_mode"],
        "used_fallback": using_fallback,
        "estimated_cost_usd": str(cost_usd),
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter49_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [route_gateway_request(r, payload["model_catalog"]) for r in payload["requests"]]
    summary = {
        "total_requests": len(results),
        "routed_approved": sum(1 for r in results if r["decision"].startswith("ROUTED_")),
        "blocked_fail_closed": sum(1 for r in results if r["decision"].startswith("BLOCKED_")),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter49_finance_model_gateway",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC_GATEWAY_HARNESS",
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
    res = run_chapter49_lab()
    print(json.dumps(res["summary"], indent=2))
