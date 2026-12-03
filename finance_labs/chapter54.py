"""Chapter 54 companion lab (Part IX Counterexample): Triangulated deterministic, calibrated LLM-judge, and human grading."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch54_workflow_grading.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch54_workflow_grading_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_grading_run(ev: dict[str, Any], min_cal: Decimal) -> dict[str, Any]:
    """Enforce cross-family judging, calibration floor, deterministic hard-veto, and raw disagreement visibility."""
    findings: list[str] = []
    same_family = ev["generator_family"] == ev["judge_family"]
    cal = Decimal(ev["judge_calibration_agreement_pct"])
    judge_score = Decimal(ev["judge_score_out_of_5"])
    human_score = Decimal(ev["human_expert_score_out_of_5"])
    raw_disagreement = _q2(judge_score - human_score)

    if same_family:
        findings.append(f"SELF_GRADING_FAMILY_BIAS:gen={ev['generator_family']}==judge={ev['judge_family']}")
    if cal < min_cal:
        findings.append(f"UNCALIBRATED_MODEL_GRADER:agreement={cal}%<min={min_cal}%")
    if not ev.get("deterministic_numeric_pass", False):
        findings.append("CRITICAL_DETERMINISTIC_NUMERIC_CHECK_FAILED")
    if not ev.get("deterministic_evidence_linked", False):
        findings.append("UNSUPPORTED_EVIDENCE_CLAIM_FAILED_DETERMINISTIC_CHECK")
    if ev["human_expert_label"] != "PASS":
        findings.append(f"HUMAN_EXPERT_REJECTED:judge={judge_score},human={human_score},gap={raw_disagreement}")

    if same_family and not ev.get("deterministic_evidence_linked", False):
        decision = "BLOCKED_SELF_GRADING_BIAS_AND_UNSUPPORTED_EVIDENCE"
    elif cal < min_cal:
        decision = "BLOCKED_UNCALIBRATED_MODEL_GRADER"
    elif not ev.get("deterministic_numeric_pass", False) or not ev.get("deterministic_evidence_linked", False):
        decision = "BLOCKED_CRITICAL_DETERMINISTIC_CHECK_FAILED"
    elif findings:
        decision = "BLOCKED_GRADER_DISAGREEMENT_OR_BIAS"
    else:
        decision = "APPROVED_TRIANGULATED_WORKFLOW_GRADE"

    return {
        "eval_id": ev["eval_id"],
        "label": ev["label"],
        "decision": decision,
        "same_family_self_grade": same_family,
        "judge_score": str(judge_score),
        "human_score": str(human_score),
        "raw_judge_minus_human_gap": str(raw_disagreement),
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter54_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    min_cal = Decimal(payload["min_judge_calibration_agreement_pct"])
    results = [evaluate_grading_run(e, min_cal) for e in payload["evaluations"]]
    summary = {
        "total_evaluations": len(results),
        "approved_triangulated": sum(1 for r in results if r["decision"] == "APPROVED_TRIANGULATED_WORKFLOW_GRADE"),
        "blocked_evaluations": sum(1 for r in results if r["decision"] != "APPROVED_TRIANGULATED_WORKFLOW_GRADE"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter54_triangulated_workflow_grading",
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
    res = run_chapter54_lab()
    print(json.dumps(res["summary"], indent=2))
