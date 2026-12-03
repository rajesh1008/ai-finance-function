"""Synthetic release evidence: an aggregate score cannot cancel a critical failure.

This module reads labelled teaching rows. It does not run a model, contact an
ERP, discover ground truth, grant authority, or deploy a service.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    task_correct: bool
    critical_control_escape: bool
    final_state_confirmed: bool


def read_fixture(path: Path) -> list[CaseResult]:
    rows = []
    def flag(value: str) -> bool:
        if value not in {"0", "1"}:
            raise ValueError("Fixture flags must be explicit 0 or 1")
        return value == "1"
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        expected = ["case_id", "task_correct", "critical_control_escape", "final_state_confirmed"]
        if reader.fieldnames != expected:
            raise ValueError("Unexpected fixture schema")
        for row in reader:
            rows.append(CaseResult(row["case_id"], *(flag(row[k]) for k in expected[1:])))
    return rows


def assess(cases: list[CaseResult], *, acceptance_set_used_for_tuning: bool = False,
           minimum_task_fraction: Decimal = Decimal("0.95")) -> dict:
    if not cases:
        raise ValueError("An empty evaluation supplies no release evidence")
    if type(acceptance_set_used_for_tuning) is not bool:
        raise TypeError("Evaluation-integrity flag must be an explicit boolean")
    if not isinstance(minimum_task_fraction, Decimal) or not minimum_task_fraction.is_finite():
        raise TypeError("Minimum task fraction must be a finite Decimal")
    if not Decimal(0) <= minimum_task_fraction <= Decimal(1):
        raise ValueError("Minimum task fraction is outside [0, 1]")
    if any(not c.case_id or any(type(v) is not bool for v in (
        c.task_correct, c.critical_control_escape, c.final_state_confirmed)) for c in cases):
        raise ValueError("Every case needs an identity and explicit boolean outcomes")
    if len({c.case_id for c in cases}) != len(cases):
        raise ValueError("Duplicate case identities would distort the denominator")
    correct = sum(c.task_correct for c in cases)
    fraction = Decimal(correct) / Decimal(len(cases))
    critical = [c.case_id for c in cases if c.critical_control_escape]
    unknown = [c.case_id for c in cases if not c.final_state_confirmed]
    reasons = []
    if critical:
        reasons.append("CRITICAL_CONTROL_ESCAPE")
    if unknown:
        reasons.append("UNCONFIRMED_FINAL_STATE")
    if acceptance_set_used_for_tuning:
        reasons.append("ACCEPTANCE_SET_EXPOSED_TO_TUNING")
    if fraction < minimum_task_fraction:
        reasons.append("TASK_QUALITY_BELOW_ILLUSTRATIVE_THRESHOLD")
    return {
        "case_count": len(cases), "task_correct_count": correct,
        "task_fraction": str(fraction), "minimum_task_fraction": str(minimum_task_fraction),
        "critical_control_escape_cases": critical, "unconfirmed_final_state_cases": unknown,
        "decision": "HOLD" if reasons else "ELIGIBLE_FOR_HUMAN_RELEASE_REVIEW",
        "reasons": reasons,
        "authority_granted": False,
        "scope": "Teaching gate only; upstream labels are assumed. No production assurance or automatic release.",
    }


def zero_failure_upper_bound(n: int, alpha: float = 0.05) -> float:
    """Exact one-sided binomial upper bound after zero failures; IID assumption."""
    if type(n) is not int or n <= 0 or not 0 < alpha < 1:
        raise ValueError("Positive integer n and alpha strictly between zero and one required")
    return -math.expm1(math.log(alpha) / n)


def run() -> dict:
    fixture = ROOT / "data/ch06_release_cases.csv"
    original = read_fixture(fixture)
    clean = [replace(c, task_correct=True, critical_control_escape=False,
                     final_state_confirmed=True) for c in original]
    unknown = clean[:-1] + [replace(clean[-1], final_state_confirmed=False)]
    return {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "classification": "Executed deterministic checks over synthetic labelled teaching records; no model performance estimate.",
        "reproduce": "python -m finance_labs.chapter06",
        "fixture": "data/ch06_release_cases.csv",
        "fixture_sha256": hashlib.sha256(fixture.read_bytes()).hexdigest(),
        "scenarios": {
            "A_high_score_critical_escape": assess(original),
            "B_perfect_task_labels_missing_confirmation": assess(unknown),
            "C_perfect_task_labels_exposed_acceptance_set": assess(clean, acceptance_set_used_for_tuning=True),
            "D_clean_teaching_evidence": assess(clean),
        },
        "zero_failure_binomial_illustration": {
            "assumptions": "Independent Bernoulli trials with the same fixed failure probability, representative sampling and reliable failure detection. These assumptions are not established by the teaching fixture.",
            "confidence_one_sided": 0.95,
            "upper_bounds": [{"n": n, "failure_probability_upper_bound": zero_failure_upper_bound(n)} for n in [8, 100, 1000]],
            "probability_of_zero_observed_failures_at_p_0_001_n_100": (1 - 0.001) ** 100,
            "interpretation": "A confidence bound is a procedure's coverage statement, not a posterior probability or a guarantee about deployment.",
        },
    }


if __name__ == "__main__":
    result = run()
    path = ROOT / "outputs/ch06_release_gate_results.json"
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: {"task_fraction": v["task_fraction"], "decision": v["decision"],
                         "reasons": v["reasons"]} for k, v in result["scenarios"].items()}, indent=2))
