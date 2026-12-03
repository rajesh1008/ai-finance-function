"""Chapter 33 companion lab: Grounded financial commentary claim extraction and verification."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch33_narrative_claims.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch33_narrative_claim_results.json"


def evaluate_commentary_case(
    case: dict[str, Any],
    approved_metrics: dict[str, str],
    evidence_store: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Verify exact numeric grounding, causal evidence attribution, and material completeness."""
    findings: list[str] = []
    criteria = {
        "exact_numbers_match": True,
        "causal_evidence_supported": True,
        "no_material_omission": True,
        "owner_reviewed": bool(case.get("business_owner_approved", False)),
    }

    # 1. Exact Decimal numerical check
    numeric_mismatches: list[dict[str, str]] = []
    for item in case.get("extracted_numbers", []):
        key = item["metric_key"]
        claimed = Decimal(item["claimed_value"])
        approved = Decimal(approved_metrics[key])
        if claimed != approved:
            criteria["exact_numbers_match"] = False
            delta = claimed - approved
            numeric_mismatches.append(
                {
                    "metric_key": key,
                    "claimed": str(claimed),
                    "approved": str(approved),
                    "delta": str(delta),
                }
            )
            findings.append(f"NUMERIC_MISMATCH:{key}:claimed={claimed},approved={approved},delta={delta}")

    # 2. Causal attribution vs operational evidence store
    causal = case.get("causal_claim")
    contradicted = False
    unsupported = False
    if causal is not None:
        cause = causal["claimed_cause"]
        cited_ids = causal.get("cited_evidence_ids", [])
        if not cited_ids:
            criteria["causal_evidence_supported"] = False
            unsupported = True
            findings.append(f"UNSUPPORTED_CAUSAL_HYPOTHESIS:{cause}:no_operational_evidence_cited")
        else:
            supported_any = False
            for eid in cited_ids:
                ev = evidence_store.get(eid)
                if not ev:
                    criteria["causal_evidence_supported"] = False
                    unsupported = True
                    findings.append(f"MISSING_EVIDENCE_REF:{eid}")
                    continue
                if cause in ev.get("contradicts_causes", []):
                    criteria["causal_evidence_supported"] = False
                    contradicted = True
                    findings.append(f"CAUSAL_CLAIM_CONTRADICTED:{cause}:by={eid}")
                if cause in ev.get("supports_causes", []):
                    supported_any = True
            if not supported_any and not contradicted:
                criteria["causal_evidence_supported"] = False
                unsupported = True
                findings.append(f"CAUSAL_CLAIM_NOT_SUPPORTED_BY_CITED_RECORDS:{cause}")

    # 3. Material linked variance completeness check
    required_vars = set(case.get("material_linked_variances_required", []))
    disclosed_vars = set(case.get("material_linked_variances_disclosed", []))
    omitted = sorted(required_vars - disclosed_vars)
    if omitted:
        criteria["no_material_omission"] = False
        for key in omitted:
            findings.append(f"MATERIAL_OMISSION:{key}:value={approved_metrics.get(key)}")

    # Compute partial-credit ratio vs strict whole-task passage (FinancialAuditBench R007 distinction)
    passed_count = sum(1 for v in criteria.values() if v)
    partial_credit_score = f"{passed_count}/{len(criteria)}"
    whole_task_passed = all(criteria.values())

    if contradicted:
        decision = "BLOCKED_CAUSAL_CLAIM_CONTRADICTED_BY_OPS_DATA"
    elif not criteria["exact_numbers_match"]:
        decision = "BLOCKED_NUMERIC_MISMATCH"
    elif not criteria["no_material_omission"]:
        decision = "BLOCKED_MATERIAL_OMISSION"
    elif unsupported:
        decision = "FLAGGED_UNSUPPORTED_CAUSAL_HYPOTHESIS"
    elif whole_task_passed:
        decision = "APPROVED_GROUNDED_NARRATIVE"
    else:
        decision = "HELD_PENDING_BUSINESS_OWNER_REVIEW"

    return {
        "case_id": case["case_id"],
        "label": case["label"],
        "decision": decision,
        "whole_task_passed": whole_task_passed,
        "partial_credit_score": partial_credit_score,
        "criteria": criteria,
        "numeric_mismatches": numeric_mismatches,
        "reviewer_notes": case.get("reviewer_notes", []),
        "posting_authority_granted": False,
        "findings": findings,
    }


def run_chapter33_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [
        evaluate_commentary_case(c, payload["approved_metrics"], payload["operational_evidence_store"])
        for c in payload["cases"]
    ]
    summary = {
        "total_cases": len(results),
        "approved_whole_task_passed": sum(1 for r in results if r["decision"] == "APPROVED_GROUNDED_NARRATIVE"),
        "blocked_or_flagged": sum(1 for r in results if r["decision"] != "APPROVED_GROUNDED_NARRATIVE"),
        "contradicted_causal_claims": sum(
            1 for r in results if r["decision"] == "BLOCKED_CAUSAL_CLAIM_CONTRADICTED_BY_OPS_DATA"
        ),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter33_narrative_claim_verification",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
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
    res = run_chapter33_lab()
    print(json.dumps(res["summary"], indent=2))
