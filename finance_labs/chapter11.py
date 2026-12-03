"""Chapter 11 lab: Inspectable enterprise finance AI architecture & trust-boundary auditor.

Audits declarative deployment topologies for five non-negotiable architectural invariants:
1. Least-privilege workload separation: INGESTION, RETRIEVAL, AI_PREPARATION, and
   DETERMINISTIC_VALIDATION workloads must NEVER hold ERP posting, payment execution,
   bank-master write, or audit-deletion scopes.
2. Zero shared credentials across distinct trust zones (prevents retrieval from
   inheriting the posting service credential).
3. Mandatory Model Gateway mediation: every AI_PREPARATION workload must route
   through an approved gateway with zero-data-retention, PII redaction, token budgets,
   and immutable trace logging enabled.
4. Human-gated execution: every AUTHORIZED_EXECUTION workload must enforce
   requires_verified_human_approval_token == True.
5. Owned stale-record lifecycle: every hop from ingestion through correction and
   replay must declare a named owner and verifiable artifact.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parents[1]
FIXTURE_PATH = BASE / "data" / "ch11_topology_spec.json"
OUTPUT_PATH = BASE / "outputs" / "ch11_architecture_audit_results.json"


def audit_topology(
    topo_name: str, topo: dict[str, Any], prohibited_scopes: set[str]
) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    gateways = {g["gateway_id"]: g for g in topo.get("model_gateways", [])}
    cred_to_zones: dict[str, set[str]] = {}

    for wl in topo.get("workloads", []):
        wid = wl["workload_id"]
        role = wl["role_class"]
        zone = wl["trust_zone"]
        cred = wl["credential_id"]
        scopes = set(wl.get("scopes", []))

        cred_to_zones.setdefault(cred, set()).add(zone)

        # Invariant 1: No prohibited execution scopes on non-execution workloads
        if role != "AUTHORIZED_EXECUTION":
            illegal = sorted(scopes & prohibited_scopes)
            if illegal:
                findings.append({
                    "severity": "CRITICAL",
                    "code": "PRIVILEGE_BOUNDARY_VIOLATION",
                    "workload_id": wid,
                    "detail": f"{role} workload holds prohibited execution scopes: {illegal}",
                })

        # Invariant 3: AI preparation must route through a governed model gateway
        if role == "AI_PREPARATION":
            gw_id = wl.get("model_gateway_id")
            if not wl.get("uses_model_gateway") or gw_id not in gateways:
                findings.append({
                    "severity": "CRITICAL",
                    "code": "UNPROXIED_MODEL_EGRESS",
                    "workload_id": wid,
                    "detail": "AI preparation workload bypasses approved Model Gateway",
                })
            else:
                gw = gateways[gw_id]
                for req_flag in (
                    "zero_data_retention_contract",
                    "pii_redaction_enabled",
                    "token_budget_enforced",
                    "immutable_trace_logging",
                ):
                    if not gw.get(req_flag):
                        findings.append({
                            "severity": "HIGH",
                            "code": "GATEWAY_CONTROL_DISABLED",
                            "workload_id": wid,
                            "detail": f"Model gateway {gw_id} missing required control {req_flag}",
                        })

        # Invariant 4: Execution workloads require verified human approval token
        if role == "AUTHORIZED_EXECUTION" and not wl.get("requires_verified_human_approval_token"):
            findings.append({
                "severity": "CRITICAL",
                "code": "UNGATED_EXECUTION_WORKLOAD",
                "workload_id": wid,
                "detail": "Authorized execution workload does not require verified human approval token",
            })

    # Invariant 2: No shared credential across distinct trust zones
    for cred, zones in sorted(cred_to_zones.items()):
        if len(zones) > 1:
            findings.append({
                "severity": "CRITICAL",
                "code": "SHARED_CREDENTIAL_ACROSS_TRUST_ZONES",
                "workload_id": cred,
                "detail": f"Credential {cred} shared across trust zones: {sorted(zones)}",
            })

    # Invariant 5: Every stale-record trace hop must be owned and produce an artifact
    trace = topo.get("stale_record_trace", [])
    if len(trace) < 5:
        findings.append({
            "severity": "HIGH",
            "code": "INCOMPLETE_STALE_RECORD_LIFECYCLE",
            "workload_id": "stale_record_trace",
            "detail": f"Expected 5 closed-loop hops (ingest->retrieve->validate->review->replay), found {len(trace)}",
        })
    for step in trace:
        if not step.get("owner") or not step.get("artifact"):
            findings.append({
                "severity": "HIGH",
                "code": "UNOWNED_STALE_RECORD_HOP",
                "workload_id": f"hop-{step.get('hop')}:{step.get('stage')}",
                "detail": f"Hop {step.get('hop')} ({step.get('stage')}) missing owner or artifact",
            })

    critical_count = sum(1 for f in findings if f["severity"] == "CRITICAL")
    return {
        "topology_id": topo_name,
        "deployment_pattern": topo["deployment_pattern"],
        "workload_count": len(topo.get("workloads", [])),
        "stale_trace_hops": len(trace),
        "critical_findings": critical_count,
        "total_findings": len(findings),
        "decision": "ELIGIBLE_FOR_ARCHITECTURE_REVIEW" if not findings else "REJECTED_ARCHITECTURE_DEFECTS",
        "deployment_authority_granted": False,
        "findings": findings,
    }


def run_lab(fixture_path: Path = FIXTURE_PATH) -> dict[str, Any]:
    raw = fixture_path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    prohibited = set(data["prohibited_scopes_for_ai_and_retrieval"])

    audits = {
        name: audit_topology(name, spec, prohibited)
        for name, spec in data["topologies"].items()
    }
    return {
        "lab": "chapter11_inspectable_architecture",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": data["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "audits": audits,
        "limitations": [
            "Declarative topology auditor validates architectural configuration contracts; live cloud IAM policies, network firewalls, and mTLS certificates must be tested independently in deployment environments.",
        ],
    }


def main() -> None:
    res = run_lab()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({
        "output": str(OUTPUT_PATH),
        "prod_decision": res["audits"]["TOPO-PROD-BOUNDED"]["decision"],
        "prod_findings": res["audits"]["TOPO-PROD-BOUNDED"]["total_findings"],
        "pilot_decision": res["audits"]["TOPO-PILOT-SHORTCUT"]["decision"],
        "pilot_critical_findings": res["audits"]["TOPO-PILOT-SHORTCUT"]["critical_findings"],
        "pilot_total_findings": res["audits"]["TOPO-PILOT-SHORTCUT"]["total_findings"],
    }, indent=2))


if __name__ == "__main__":
    main()
