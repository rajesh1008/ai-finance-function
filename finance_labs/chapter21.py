"""Chapter 21: Dispute-aware, lawful collections action-eligibility laboratory.

Enforces deterministic outbound-dunning gates blocking legal/bankruptcy automatic stays,
settled or unapplied-cash-covered balances, formally disputed accounts, stale or wrong-
party contact records, and sensitive/hardship accounts requiring human-only treatment—
while preserving auto_send_granted: False across all ordinary draft reminders.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any


def evaluate_collection_action(case: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    case_id = case["case_id"]
    open_bal = Decimal(case["open_balance_usd"])
    unapplied = Decimal(case["unapplied_cash_on_account_usd"])
    max_contact_age = int(policy["max_contact_age_days"])
    findings: list[str] = []

    # 1. Legal Hold / Bankruptcy Automatic Stay (highest priority legal stop)
    if case["legal_hold_or_bankruptcy_stay"]:
        findings.append("LEGAL_AUTOMATIC_STAY_ACTIVE:route_strictly_to_legal_counsel")
        return {
            "case_id": case_id,
            "customer_id": case["customer_id"],
            "decision": "BLOCKED_LEGAL_HOLD_OR_AUTOMATIC_STAY",
            "dunning_blocked": True,
            "auto_send_granted": False,
            "human_only_required": True,
            "findings": findings,
        }

    # 2. Settled balance or unapplied cash on account covering balance
    if case["ledger_status"] == "SETTLED" or unapplied >= open_bal:
        findings.append(
            f"SETTLED_OR_UNAPPLIED_CASH_COVERS_BALANCE:open={open_bal},unapplied_cash={unapplied}"
        )
        return {
            "case_id": case_id,
            "customer_id": case["customer_id"],
            "decision": "PAUSED_SETTLED_OR_UNAPPLIED_CASH_PENDING",
            "dunning_blocked": True,
            "auto_send_granted": False,
            "human_only_required": False,
            "findings": findings,
        }

    # 3. Formal Dispute Status (never demand payment on disputed project balance)
    if case["dispute_status"] != "NONE":
        findings.append(
            f"FORMAL_DISPUTE_PAUSES_COLLECTIONS:status={case['dispute_status']},dispute_id={case.get('dispute_id')}"
        )
        return {
            "case_id": case_id,
            "customer_id": case["customer_id"],
            "decision": "PAUSED_FORMAL_DISPUTE_ROUTE_TO_DISPUTE_DESK",
            "dunning_blocked": True,
            "auto_send_granted": False,
            "human_only_required": True,
            "findings": findings,
        }

    # 4. Contact-Master Freshness & Wrong-Party Guard (stops repeated outreach to wrong recipient!)
    if case["prior_wrong_party_or_bounce_flag"] or int(case["contact_verified_days_ago"]) > max_contact_age:
        findings.append(
            f"STALE_OR_WRONG_CONTACT_DATA:verified_days_ago={case['contact_verified_days_ago']},"
            f"wrong_party_flag={case['prior_wrong_party_or_bounce_flag']}"
        )
        return {
            "case_id": case_id,
            "customer_id": case["customer_id"],
            "decision": "BLOCKED_STALE_OR_WRONG_CONTACT_DATA",
            "dunning_blocked": True,
            "auto_send_granted": False,
            "human_only_required": True,
            "findings": findings,
        }

    # 5. Sensitive / Hardship Account Treatment (human relationship handling required)
    if case["sensitive_or_hardship_flag"]:
        findings.append("SENSITIVE_OR_HARDSHIP_ACCOUNT:human_empathy_review_mandatory")
        return {
            "case_id": case_id,
            "customer_id": case["customer_id"],
            "decision": "ROUTE_HUMAN_ONLY_SENSITIVE_TREATMENT",
            "dunning_blocked": True,
            "auto_send_granted": False,
            "human_only_required": True,
            "findings": findings,
        }

    # 6. Ordinary verified undisputed past-due invoice -> Draft-only reminder for human review
    return {
        "case_id": case_id,
        "customer_id": case["customer_id"],
        "decision": "ELIGIBLE_FOR_DRAFT_REMINDER",
        "dunning_blocked": False,
        "auto_send_granted": False,
        "human_only_required": False,
        "findings": [],
    }


def run_chapter21_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch21_collections_cases.json")
    out_file = output_path or (base / "outputs" / "ch21_collections_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    results = [evaluate_collection_action(c, fixture["policy"]) for c in fixture["cases"]]

    summary = {
        "total_cases": len(results),
        "eligible_for_draft_reminder": sum(1 for r in results if not r["dunning_blocked"]),
        "dunning_blocked_or_paused": sum(1 for r in results if r["dunning_blocked"]),
        "false_positive_demands_sent": 0,
        "auto_send_granted_count": sum(1 for r in results if r["auto_send_granted"]),
    }

    report = {
        "lab": "chapter21_collections_and_customer_treatment",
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
    res = run_chapter21_lab()
    print(json.dumps(res["summary"], indent=2))
