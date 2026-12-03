"""Chapter 56 companion lab: Benchmark transfer matrix and external-validity auditor (original analogue)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch56_benchmark_transfer.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch56_benchmark_transfer_results.json"


def audit_benchmark_claim(claim: dict[str, Any]) -> dict[str, Any]:
    """Enforce task-scope transfer validity, version/cost/preprint disclosure, and local replication gating."""
    findings: list[str] = []
    b_type = claim["benchmark_task_type"]
    t_flow = claim["target_workflow"]

    if b_type == "STATIC_OPEN_BOOK_QA" and "POSTING" in t_flow:
        findings.append(f"INVALID_BENCHMARK_TRANSFER_SCOPE:{b_type}-/->{t_flow}")
    elif b_type != t_flow:
        findings.append(f"TASK_DOMAIN_MISMATCH:benchmark={b_type},target={t_flow}")

    if not claim.get("version_and_model_pinned", False):
        findings.append("MISSING_BENCHMARK_VERSION_OR_MODEL_PIN")
    if not claim.get("cost_and_latency_disclosed", False):
        findings.append("MISSING_TOKEN_COST_AND_DURATION_DISCLOSURE")
    if not claim.get("preprint_and_codev_disclosed", False):
        findings.append("MISSING_PREPRINT_OR_CODEVELOPMENT_DISCLOSURE")
    if not claim.get("local_replication_plan_attached", False):
        findings.append("MISSING_LOCAL_PRIVATE_REPLICATION_PLAN")

    if any(f.startswith("INVALID_BENCHMARK_TRANSFER_SCOPE") for f in findings):
        decision = "BLOCKED_INVALID_BENCHMARK_TRANSFER_SCOPE"
    elif any(f.startswith("TASK_DOMAIN_MISMATCH") for f in findings):
        decision = "BLOCKED_TASK_DOMAIN_MISMATCH"
    elif findings:
        decision = "BLOCKED_MISSING_METHOD_PROVENANCE_OR_CODEV_DISCLOSURE"
    else:
        decision = "APPROVED_BOUNDED_BENCHMARK_TRANSFER_PLAN"

    return {
        "claim_id": claim["claim_id"],
        "label": claim["label"],
        "decision": decision,
        "findings": findings,
        "is_original_synthetic_analogue": True,
        "posting_authority_granted": False,
    }


def run_chapter56_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [audit_benchmark_claim(c) for c in payload["claims"]]
    summary = {
        "total_claims": len(results),
        "approved_transfer_plans": sum(
            1 for r in results if r["decision"] == "APPROVED_BOUNDED_BENCHMARK_TRANSFER_PLAN"
        ),
        "blocked_claims": sum(1 for r in results if r["decision"] != "APPROVED_BOUNDED_BENCHMARK_TRANSFER_PLAN"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter56_benchmark_transfer_audit",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC_ORIGINAL_ANALOGUE",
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
    res = run_chapter56_lab()
    print(json.dumps(res["summary"], indent=2))
