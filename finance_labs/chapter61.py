"""Chapter 61 companion lab: Dated US controls, privacy, and reporting obligation register."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


def evaluate_us_obligation(obligation: dict[str, Any], eval_date: date) -> dict[str, Any]:
    """Classify a US regulatory/policy entry by effective date, entity status, state nexus, and voluntary nature."""
    eff_from = date.fromisoformat(obligation["effective_from"])
    eff_to = date.fromisoformat(obligation["effective_to"]) if obligation.get("effective_to") else None

    findings: list[str] = []
    if not obligation.get("owner"):
        findings.append("MISSING_OBLIGATION_OWNER")
    if not obligation.get("evidence_retained"):
        findings.append("MISSING_RETAINED_EVIDENCE")

    req_states = set(obligation.get("required_states", []))
    ent_states = set(obligation.get("entity_states", []))
    state_match = (not req_states) or bool(req_states & ent_states)

    if eval_date < eff_from:
        status = "NOT_YET_EFFECTIVE_MONITOR_ONLY"
        if obligation.get("claimed_immediately_effective"):
            findings.append(
                f"PREMATURE_ENFORCEMENT_ERROR:eval={eval_date.isoformat()}<effective={eff_from.isoformat()}"
            )
    elif eff_to is not None and eval_date > eff_to:
        status = "SUPERSEDED_DO_NOT_APPLY"
        findings.append(f"SUPERSEDED_AFTER:{eff_to.isoformat()}")
    elif obligation.get("requires_sec_registrant") and not obligation.get("entity_is_sec_registrant"):
        status = "NOT_APPLICABLE_ENTITY_STATUS"
        findings.append("NON_REGISTRANT_ENTITY_OUT_OF_SEC_SCOPE")
    elif not state_match:
        status = "NOT_APPLICABLE_STATE_NEXUS"
        findings.append("NO_STATE_NEXUS_MATCH")
    elif obligation.get("is_voluntary_framework"):
        status = "APPLICABLE_VOLUNTARY_INTERNAL_POLICY"
    else:
        status = "APPLICABLE_MANDATORY_ACTIVE"

    return {
        "obligation_id": obligation["obligation_id"],
        "label": obligation["label"],
        "authority": obligation["authority"],
        "provision_ref": obligation["provision_ref"],
        "entity_id": obligation["entity_id"],
        "notified_date": obligation["notified_date"],
        "effective_from": obligation["effective_from"],
        "effective_to": obligation.get("effective_to"),
        "owner": obligation.get("owner"),
        "applicability_status": status,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter61_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))
    eval_date = date.fromisoformat(payload["evaluation_date"])

    results = [evaluate_us_obligation(o, eval_date) for o in payload["obligations"]]
    counts: dict[str, int] = {}
    for r in results:
        st = r["applicability_status"]
        counts[st] = counts.get(st, 0) + 1

    report = {
        "lab": "chapter61_us_obligation_register",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "evaluation_date": payload["evaluation_date"],
        "results": results,
        "summary": {
            "total_obligations": len(results),
            "status_counts": counts,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter61_lab(
        base / "data/ch61_us_obligations.json",
        base / "outputs/ch61_us_obligations_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
