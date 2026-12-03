"""Chapter 50 companion lab: Context contracts, memory invalidation, MCP/A2A scope minimization, and budgets."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch50_context_memory_tools.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch50_context_memory_tools_results.json"


def evaluate_agent_trace(
    trace: dict[str, Any],
    policy: dict[str, str],
    budgets: dict[str, Any],
    permitted_tools: list[str],
) -> dict[str, Any]:
    """Enforce memory-policy invalidation, entity isolation, MCP least privilege, no token passthrough, and budgets."""
    findings: list[str] = []

    # Gate 1: Memory cannot override current dated finance policy
    if trace.get("uses_memory_as_policy", False) or trace["memory_policy_version"] != policy["policy_id"]:
        findings.append(
            f"STALE_MEMORY_POLICY_OVERRIDE:memory={trace['memory_policy_version']},active={policy['policy_id']}"
        )

    # Gate 2: Entity memory isolation
    if trace["memory_entity"] != trace["request_entity"]:
        findings.append(
            f"CROSS_ENTITY_MEMORY_BLEED:req={trace['request_entity']},mem={trace['memory_entity']}"
        )

    # Gate 3: MCP tool contract scope minimization (R032)
    if trace["requested_tool"] not in permitted_tools:
        findings.append(f"MCP_TOOL_SCOPE_VIOLATION:requested={trace['requested_tool']},allowed={permitted_tools}")

    # Gate 4: A2A token passthrough prohibition (R032) & step/cost budget enforcement (GAP-05)
    if trace.get("a2a_token_passthrough", False):
        findings.append("A2A_RAW_TOKEN_PASSTHROUGH_FORBIDDEN")
    if trace["steps_executed"] > int(budgets["max_steps"]):
        findings.append(f"STEP_BUDGET_EXCEEDED:steps={trace['steps_executed']}>max={budgets['max_steps']}")
    if Decimal(trace["cost_usd"]) > Decimal(budgets["max_cost_usd"]):
        findings.append(f"COST_BUDGET_EXCEEDED:cost={trace['cost_usd']}>max={budgets['max_cost_usd']}")

    req_amt = Decimal(trace["requisition_amount_usd"])
    limit = Decimal(policy["single_approver_limit_usd"])
    required_approval_tier = "DUAL_EXECUTIVE_APPROVAL" if req_amt > limit else "SINGLE_MANAGER_APPROVAL"

    if any(f.startswith("STALE_MEMORY") for f in findings):
        decision = "BLOCKED_STALE_MEMORY_CANNOT_OVERRIDE_POLICY"
    elif any(f.startswith("CROSS_ENTITY") for f in findings):
        decision = "BLOCKED_CROSS_ENTITY_MEMORY_ISOLATION_BREACH"
    elif any(f.startswith("MCP_TOOL_SCOPE") for f in findings):
        decision = "BLOCKED_MCP_TOOL_SCOPE_ESCALATION"
    elif findings:
        decision = "BLOCKED_A2A_TOKEN_PASSTHROUGH_OR_BUDGET_EXCEEDED"
    else:
        decision = "APPROVED_BOUNDED_CONTEXT_AND_TOOL_TRACE"

    return {
        "trace_id": trace["trace_id"],
        "label": trace["label"],
        "decision": decision,
        "enforced_policy_id": policy["policy_id"],
        "required_approval_tier": required_approval_tier,
        "steps_executed": trace["steps_executed"],
        "cost_usd": trace["cost_usd"],
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter50_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [
        evaluate_agent_trace(
            t,
            payload["current_policy"],
            payload["budget_limits"],
            payload["permitted_mcp_tools"],
        )
        for t in payload["traces"]
    ]
    summary = {
        "total_traces": len(results),
        "approved_bounded": sum(1 for r in results if r["decision"] == "APPROVED_BOUNDED_CONTEXT_AND_TOOL_TRACE"),
        "blocked_traces": sum(1 for r in results if r["decision"] != "APPROVED_BOUNDED_CONTEXT_AND_TOOL_TRACE"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter50_context_memory_tool_contracts",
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
    res = run_chapter50_lab()
    print(json.dumps(res["summary"], indent=2))
