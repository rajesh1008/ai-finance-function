"""Chapter 17: Tamper-proof exception desk, T&E, service accrual, and H2R payroll queue simulator.

Enforces risk-weighted priority scoring, blocks disappearance of high-value exceptions
through label reclassification, enforces dual sign-off for junior review rotation
(Maya Chen + senior reviewer), detects T&E split transactions, validates Hire-to-Retire
(H2R) payroll accrual stub math, and preserves immutable transition & cumulative ageing
history across reopened items.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

CENT = Decimal("0.01")


def compute_priority(
    amount_usd: Decimal,
    age_days: int,
    close_cutoff_critical: bool,
    fraud_or_compliance_flag: bool,
) -> str:
    """Deterministic consequence-weighted priority tier (never FIFO)."""
    if amount_usd >= Decimal("50000.00") or (close_cutoff_critical and amount_usd >= Decimal("25000.00") and age_days >= 10):
        return "P0_CRITICAL"
    if fraud_or_compliance_flag or amount_usd >= Decimal("25000.00") or (close_cutoff_critical and amount_usd >= Decimal("10000.00")):
        return "P1_HIGH"
    if amount_usd >= Decimal("2500.00") or age_days >= 7:
        return "P2_STANDARD"
    return "P3_LOW"


def simulate_exception_case(case: dict[str, Any], as_of: date, policy: dict[str, Any]) -> dict[str, Any]:
    case_id = case["case_id"]
    amount_usd = Decimal(case["amount_usd"])
    opened_date = date.fromisoformat(case["opened_date"])
    cumulative_age_days = (as_of - opened_date).days
    reclass_lock_usd = Decimal(policy["high_value_reclass_lock_usd"])
    te_threshold = Decimal(policy["te_receipt_threshold_usd"])

    priority = compute_priority(
        amount_usd,
        cumulative_age_days,
        bool(case["close_cutoff_critical"]),
        bool(case["fraud_or_compliance_flag"]),
    )

    history = list(case["initial_history"])
    current_status = history[-1]["status"]
    current_category = case["category"]
    reopen_count = 0
    control_flags: list[str] = []
    junior_preparer: str | None = None
    senior_approver: str | None = None

    # Validate T&E split-expense pattern if card_transactions present
    if "card_transactions" in case:
        txs = case["card_transactions"]
        all_below_threshold = all(Decimal(t["amount_usd"]) < te_threshold for t in txs)
        combined = sum((Decimal(t["amount_usd"]) for t in txs), Decimal("0.00"))
        same_merchant = len({t["merchant"] for t in txs}) == 1
        if len(txs) >= 2 and same_merchant and all_below_threshold and combined >= te_threshold:
            control_flags.append(
                f"SPLIT_EXPENSE_THRESHOLD_EVASION:count={len(txs)},combined={combined}>=threshold={te_threshold}"
            )

    # Verify H2R payroll stub arithmetic if present
    if "h2r_accrual_summary" in case:
        h2r = case["h2r_accrual_summary"]
        expected_wages = (
            Decimal(h2r["total_biweekly_gross_usd"])
            * Decimal(h2r["june_stub_days"])
            / Decimal(h2r["total_period_days"])
        ).quantize(CENT, rounding=ROUND_HALF_UP)
        if expected_wages != Decimal(h2r["june_accrued_wages_usd"]):
            control_flags.append(
                f"H2R_STUB_ARITHMETIC_MISMATCH:expected={expected_wages},reported={h2r['june_accrued_wages_usd']}"
            )
        else:
            control_flags.append(
                f"H2R_STUB_VERIFIED_UNMAPPED_CC:{h2r['unmapped_cost_center']}=${h2r['unmapped_variance_usd']}"
            )

    # Process state transitions with tamper-proof invariants
    for act in case["attempted_actions"]:
        action = act["action"]
        target = act["target_status"]
        evidence_refs = act.get("evidence_refs", [])

        if action == "RECLASSIFY_AND_CLOSE":
            if amount_usd >= reclass_lock_usd and not evidence_refs:
                control_flags.append(
                    f"BLOCKED_RECLASSIFICATION_CLOSE_ATTEMPT:amount={amount_usd}>={reclass_lock_usd},"
                    f"attempted_label={act.get('new_category')},evidence_count=0"
                )
                history.append(
                    {
                        "ts": act["ts"],
                        "actor": act["actor"],
                        "action": "BLOCKED_RECLASSIFY_AND_CLOSE",
                        "status": current_status,
                        "note": "Control blocked label-reclassification clearance without documentary evidence",
                    }
                )
                continue

        if action == "SUBMIT_ACCRUAL_DRAFT":
            junior_preparer = act["actor"]
            current_status = target
            history.append(
                {
                    "ts": act["ts"],
                    "actor": act["actor"],
                    "action": action,
                    "status": current_status,
                    "evidence_refs": evidence_refs,
                }
            )
            continue

        if action == "APPROVE_EVIDENCE_RESOLUTION":
            if policy.get("junior_rotation_requires_senior_reviewer") and junior_preparer is not None:
                if act["actor"] == junior_preparer or act.get("role") != "SENIOR_REVIEWER":
                    control_flags.append("BLOCKED_SELF_APPROVAL_IN_JUNIOR_ROTATION")
                    continue
                senior_approver = act["actor"]
            current_status = target
            history.append(
                {
                    "ts": act["ts"],
                    "actor": act["actor"],
                    "action": action,
                    "status": current_status,
                    "evidence_refs": evidence_refs,
                }
            )
            continue

        if action == "REOPEN":
            reopen_count += 1
            current_status = target
            control_flags.append(
                f"REOPENED_CUMULATIVE_AGE_PRESERVED:reopen_count={reopen_count},true_age_days={cumulative_age_days}"
            )
            history.append(
                {
                    "ts": act["ts"],
                    "actor": act["actor"],
                    "action": action,
                    "status": current_status,
                    "evidence_refs": evidence_refs,
                }
            )
            continue

        if action == "SCHEDULE_RETRY" and case["root_cause_type"] != "TRANSIENT_TECHNICAL":
            control_flags.append("BLOCKED_USELESS_MODEL_RETRY_ON_EVIDENCE_GAP")
            continue

        # Standard valid escalation / provisional resolution / transient retry
        current_status = target
        history.append(
            {
                "ts": act["ts"],
                "actor": act["actor"],
                "action": action,
                "status": current_status,
                "evidence_refs": evidence_refs,
            }
        )

    return {
        "case_id": case_id,
        "category": current_category,
        "root_cause_type": case["root_cause_type"],
        "amount_usd": str(amount_usd),
        "priority": priority,
        "cumulative_age_days": cumulative_age_days,
        "final_status": current_status,
        "reopen_count": reopen_count,
        "history_length": len(history),
        "dual_signoff_verified": (junior_preparer is not None and senior_approver is not None and junior_preparer != senior_approver),
        "posting_authority_granted": False,
        "control_flags": control_flags,
        "history": history,
    }


def run_chapter17_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch17_exception_queue.json")
    out_file = output_path or (base / "outputs" / "ch17_exception_queue_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    as_of = date.fromisoformat(fixture["as_of_date"])
    results = [simulate_exception_case(c, as_of, fixture["policy"]) for c in fixture["cases"]]

    summary = {
        "total_cases": len(results),
        "p0_critical_count": sum(1 for r in results if r["priority"] == "P0_CRITICAL"),
        "reclassification_attempts_blocked": sum(
            1 for r in results if any("BLOCKED_RECLASSIFICATION_CLOSE_ATTEMPT" in f for f in r["control_flags"])
        ),
        "reopened_items_with_preserved_history": sum(1 for r in results if r["reopen_count"] > 0),
        "junior_rotation_dual_signoff_count": sum(1 for r in results if r["dual_signoff_verified"]),
        "retry_eligible_technical_only": sum(
            1 for r in results if r["final_status"] == "RETRY_ELIGIBLE_TRANSIENT_TECH"
        ),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }

    report = {
        "lab": "chapter17_exception_desk_and_accruals",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": fixture["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "as_of_date": fixture["as_of_date"],
        "results": results,
        "summary": summary,
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter17_lab()
    print(json.dumps(res["summary"], indent=2))
