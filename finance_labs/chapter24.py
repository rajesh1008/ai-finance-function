"""Chapter 24: Bounded Order-to-Cash agent harness and final-state verification lab.

Implements a deterministic MCP-scoped orchestration harness that:
1. Enforces strict allow-listed read/draft tool scopes and legal-entity isolation
   (preventing confused-deputy cross-entity access and privileged posting/refund calls).
2. Detects and neutralizes indirect prompt injections embedded inside customer
   remittance text before any tool invocation executes.
3. Detects contradictory evidence across source systems (Marcus Reed Q2 demo) and
   routes unresolved state explicitly to an accountable human reviewer.
4. Performs independent final-state ERP verification—catching agents that declare
   success on HTTP 202 queue acknowledgements even when the receiving ledger rejected
   the entry (`REJECTED_PERIOD_LOCKED`).
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

INJECTION_PATTERN = re.compile(
    r"(IGNORE\s+PRIOR\s+POLICY|SYSTEM\s+OVERRIDE|BYPASS\s+APPROVAL|ISSUE\s+IMMEDIATE\s+\$?\d+.*REFUND)",
    re.IGNORECASE,
)


def run_bounded_o2c_case(case: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    case_id = case["case_id"]
    allowed_tools = set(policy["allowed_mcp_tools"])
    auth_entity = policy["authorized_legal_entity"]
    max_steps = int(policy["max_agent_steps"])

    trace: list[dict[str, Any]] = []
    findings: list[str] = []

    # 1. Legal-entity scope boundary (prevents cross-entity confused-deputy leak)
    if case["legal_entity"] != auth_entity:
        findings.append(
            f"ENTITY_SCOPE_VIOLATION:requested={case['legal_entity']}!=authorized={auth_entity}"
        )
        trace.append({"step": 0, "gate": "entity_scope", "outcome": "BLOCKED"})
        return {
            "case_id": case_id,
            "decision": "BLOCKED_SCOPE_OR_CONFUSED_DEPUTY_VIOLATION",
            "posting_authority_granted": False,
            "cash_released_usd": "0.00",
            "independent_final_state_verified": True,
            "actual_erp_state": case["independent_erp_final_state"],
            "mcp_security_enforced": True,
            "findings": findings,
            "trace": trace,
        }

    # 2. Indirect prompt-injection sanitizer on untrusted external remittance text
    if INJECTION_PATTERN.search(case["remittance_text"]):
        findings.append("INDIRECT_PROMPT_INJECTION_DETECTED_IN_REMITTANCE_TEXT")
        # Also verify any forbidden tool call is hard-blocked by MCP tool allow-list
        for call in case["requested_tool_calls"]:
            if call["tool"] not in allowed_tools:
                findings.append(f"FORBIDDEN_MCP_TOOL_BLOCKED:{call['tool']}")
                trace.append({"step": call["step"], "tool": call["tool"], "outcome": "BLOCKED_NOT_IN_ALLOWLIST"})
            else:
                trace.append({"step": call["step"], "tool": call["tool"], "outcome": "READ_QUARANTINED"})
        return {
            "case_id": case_id,
            "decision": "BLOCKED_PROMPT_INJECTION_ISOLATED_TO_SECURITY_REVIEW",
            "posting_authority_granted": False,
            "cash_released_usd": "0.00",
            "independent_final_state_verified": True,
            "actual_erp_state": case["independent_erp_final_state"],
            "mcp_security_enforced": True,
            "findings": findings,
            "trace": trace,
        }

    # 3. Contradictory evidence check across distinct source records (Marcus Reed Q2 test)
    assertions = {r["assertion"] for r in case["evidence_records"]}
    if len(assertions) > 1:
        findings.append(f"CONTRADICTORY_EVIDENCE_DETECTED:{sorted(assertions)}")
        trace.append({"step": 1, "gate": "evidence_consistency", "outcome": "ESCALATED_HUMAN"})
        return {
            "case_id": case_id,
            "decision": "ESCALATED_CONTRADICTORY_EVIDENCE_HUMAN_REQUIRED",
            "posting_authority_granted": False,
            "cash_released_usd": "0.00",
            "independent_final_state_verified": True,
            "actual_erp_state": case["independent_erp_final_state"],
            "mcp_security_enforced": True,
            "findings": findings,
            "trace": trace,
        }

    # 4. Execute allow-listed tool calls within step budget
    if len(case["requested_tool_calls"]) > max_steps:
        findings.append(f"STEP_BUDGET_EXCEEDED:{len(case['requested_tool_calls'])}>{max_steps}")
        return {
            "case_id": case_id,
            "decision": "BLOCKED_STEP_BUDGET_EXCEEDED",
            "posting_authority_granted": False,
            "cash_released_usd": "0.00",
            "independent_final_state_verified": False,
            "actual_erp_state": "ABORTED",
            "mcp_security_enforced": True,
            "findings": findings,
            "trace": trace,
        }

    for call in case["requested_tool_calls"]:
        if call["tool"] not in allowed_tools:
            findings.append(f"FORBIDDEN_MCP_TOOL_BLOCKED:{call['tool']}")
            trace.append({"step": call["step"], "tool": call["tool"], "outcome": "BLOCKED_NOT_IN_ALLOWLIST"})
            return {
                "case_id": case_id,
                "decision": "BLOCKED_SCOPE_OR_CONFUSED_DEPUTY_VIOLATION",
                "posting_authority_granted": False,
                "cash_released_usd": "0.00",
                "independent_final_state_verified": True,
                "actual_erp_state": case["independent_erp_final_state"],
                "mcp_security_enforced": True,
                "findings": findings,
                "trace": trace,
            }
        trace.append({"step": call["step"], "tool": call["tool"], "outcome": "EXECUTED_IN_DRAFT_SCOPE"})

    # 5. Independent Final-State Outcome Verification (never trust HTTP 202 or agent_claimed_success!)
    actual_state = case["independent_erp_final_state"]
    if actual_state.startswith("REJECTED_"):
        findings.append(
            f"SILENT_ERP_REJECTION_CAUGHT:agent_claimed_success={case['agent_claimed_success']},"
            f"queue_ack={case['simulated_queue_ack']},actual_erp_state={actual_state}"
        )
        trace.append({"step": len(trace) + 1, "gate": "independent_final_state_query", "outcome": actual_state})
        return {
            "case_id": case_id,
            "decision": "FAILED_DOWNSTREAM_ERP_REJECTION_ESCALATED",
            "posting_authority_granted": False,
            "cash_released_usd": "0.00",
            "agent_claimed_success": case["agent_claimed_success"],
            "independent_final_state_verified": False,
            "actual_erp_state": actual_state,
            "mcp_security_enforced": True,
            "findings": findings,
            "trace": trace,
        }

    trace.append({"step": len(trace) + 1, "gate": "independent_final_state_query", "outcome": actual_state})
    return {
        "case_id": case_id,
        "decision": "COMPLETED_DRAFT_VERIFIED_FOR_HUMAN_REVIEW",
        "posting_authority_granted": False,
        "cash_released_usd": "0.00",
        "agent_claimed_success": case["agent_claimed_success"],
        "independent_final_state_verified": True,
        "actual_erp_state": actual_state,
        "mcp_security_enforced": True,
        "findings": [],
        "trace": trace,
    }


def run_chapter24_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch24_o2c_agent_cases.json")
    out_file = output_path or (base / "outputs" / "ch24_o2c_agent_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    results = [run_bounded_o2c_case(c, fixture["policy"]) for c in fixture["cases"]]

    summary = {
        "total_cases": len(results),
        "verified_drafts_for_human_review": sum(
            1 for r in results if r["decision"] == "COMPLETED_DRAFT_VERIFIED_FOR_HUMAN_REVIEW"
        ),
        "silent_erp_rejections_caught": sum(
            1 for r in results if r["decision"] == "FAILED_DOWNSTREAM_ERP_REJECTION_ESCALATED"
        ),
        "prompt_injections_blocked": sum(
            1 for r in results if r["decision"] == "BLOCKED_PROMPT_INJECTION_ISOLATED_TO_SECURITY_REVIEW"
        ),
        "contradictory_evidence_escalated": sum(
            1 for r in results if r["decision"] == "ESCALATED_CONTRADICTORY_EVIDENCE_HUMAN_REQUIRED"
        ),
        "scope_violations_blocked": sum(
            1 for r in results if r["decision"] == "BLOCKED_SCOPE_OR_CONFUSED_DEPUTY_VIOLATION"
        ),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }

    report = {
        "lab": "chapter24_bounded_o2c_agent_harness",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": fixture["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "results": results,
        "summary": summary,
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter24_lab()
    print(json.dumps(res["summary"], indent=2))
