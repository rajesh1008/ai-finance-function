"""Chapter 58 companion lab: Partial-outage telemetry and financial state-reconciliation drill."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def evaluate_outage_drill(drill: dict[str, Any], slo: dict[str, int]) -> dict[str, Any]:
    """Evaluate both operational telemetry and financial state reconciliation after an outage."""
    latency_green = int(drill["p95_latency_ms"]) <= int(slo["max_p95_latency_ms"])
    feed_fresh = int(drill["feed_staleness_minutes"]) <= int(slo["max_feed_staleness_minutes"])
    queue_healthy = int(drill["review_queue_depth"]) <= int(slo["max_review_queue_depth"])

    unremediated_stale = max(
        0, int(drill["stale_source_drafts_generated"]) - int(drill["stale_source_drafts_remediated"])
    )
    unreconciled = int(drill["unreconciled_approval_delta"])
    lost_approvals = int(drill["lost_approvals_count"])
    duplicates = int(drill["duplicate_external_actions_detected"])

    findings: list[str] = []
    if not drill.get("incident_commander"):
        findings.append("MISSING_INCIDENT_COMMANDER")
    if not drill.get("finance_owner"):
        findings.append("MISSING_FINANCE_OWNER")
    if not feed_fresh:
        findings.append(
            f"STALE_UPSTREAM_FEED:{drill['feed_staleness_minutes']}m>SLO_{slo['max_feed_staleness_minutes']}m"
        )
    if not queue_healthy:
        findings.append(
            f"REVIEW_QUEUE_SLO_BREACH:{drill['review_queue_depth']}>SLO_{slo['max_review_queue_depth']}"
        )
    if unremediated_stale > 0:
        findings.append(f"UNREMEDIATED_STALE_SOURCE_DRAFTS:{unremediated_stale}")
    if unreconciled > 0:
        findings.append(f"UNRECONCILED_APPROVAL_STATE_DELTA:{unreconciled}")
    if lost_approvals > 0:
        findings.append(f"LOST_HUMAN_APPROVALS:{lost_approvals}")
    if duplicates > 0:
        findings.append(f"DUPLICATE_EXTERNAL_ACTIONS:{duplicates}")
    if not drill.get("openlineage_run_trace_complete"):
        findings.append("INCOMPLETE_OPENLINEAGE_RUN_TRACE")

    financial_state_reconciled = (
        feed_fresh
        and unremediated_stale == 0
        and unreconciled == 0
        and lost_approvals == 0
        and duplicates == 0
        and bool(drill.get("openlineage_run_trace_complete"))
    )

    if duplicates > 0 or not drill.get("incident_commander"):
        decision = "INCIDENT_ESCALATED_DUPLICATE_ACTION_OR_UNOWNED"
    elif lost_approvals > 0 or not drill.get("openlineage_run_trace_complete"):
        decision = "INCIDENT_ESCALATED_LOST_APPROVALS_OR_LINEAGE_GAP"
    elif latency_green and not financial_state_reconciled:
        decision = "INCIDENT_OPEN_STATE_INCONSISTENT_DESPITE_GREEN_LATENCY"
    elif findings:
        decision = "INCIDENT_OPEN_SLO_BREACH"
    else:
        decision = "SERVICE_RESTORED_AND_STATE_RECONCILED"

    return {
        "incident_id": drill["incident_id"],
        "label": drill["label"],
        "incident_commander": drill.get("incident_commander"),
        "finance_owner": drill.get("finance_owner"),
        "p95_latency_ms": int(drill["p95_latency_ms"]),
        "latency_slo_green": latency_green,
        "feed_staleness_minutes": int(drill["feed_staleness_minutes"]),
        "review_queue_depth": int(drill["review_queue_depth"]),
        "unremediated_stale_drafts": unremediated_stale,
        "unreconciled_approval_delta": unreconciled,
        "lost_approvals_count": lost_approvals,
        "duplicate_external_actions_detected": duplicates,
        "financial_state_reconciled": financial_state_reconciled,
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter58_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))
    slo = payload["slo_thresholds"]

    results = [evaluate_outage_drill(d, slo) for d in payload["drills"]]
    restored = sum(1 for r in results if r["decision"] == "SERVICE_RESTORED_AND_STATE_RECONCILED")
    open_or_escalated = len(results) - restored

    report = {
        "lab": "chapter58_outage_recovery_reconciliation",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "slo_thresholds": slo,
        "results": results,
        "summary": {
            "total_drills": len(results),
            "service_restored_and_reconciled": restored,
            "incidents_held_open_or_escalated": open_or_escalated,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter58_lab(
        base / "data/ch58_outage_recovery.json",
        base / "outputs/ch58_outage_recovery_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
