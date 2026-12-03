"""Chapter 22: Credit notes, refund entitlement caps, and revenue-leakage deduplication lab.

Enforces linked-document net balance reconciliation across invoices, cash receipts,
prior credits, and short-pay disputes; caps refunds strictly to verified net cash
overpayment entitlement; blocks changed refund beneficiary accounts; and prevents
double-counting a single discrepancy across multiple benefit buckets or booking
unverified leakage hypotheses as recoverable revenue.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

CENT = Decimal("0.01")


def _d(v: Any) -> Decimal:
    return Decimal(str(v)).quantize(CENT, rounding=ROUND_HALF_UP)


def evaluate_credit_refund_case(case: dict[str, Any]) -> dict[str, Any]:
    case_id = case["case_id"]
    ctype = case["case_type"]
    findings: list[str] = []

    if ctype == "LEAKAGE_VALUE":
        claims = case["claimed_benefits"]
        raw_claimed = sum((_d(c["amount_usd"]) for c in claims), Decimal("0.00"))
        # Single discrepancy_id can carry at most its single underlying economic value (never summed twice!)
        unique_economic_value = max((_d(c["amount_usd"]) for c in claims), default=Decimal("0.00"))
        double_counted = raw_claimed - unique_economic_value

        if double_counted > Decimal("0.00"):
            findings.append(
                f"DOUBLE_COUNTING_ELIMINATED:discrepancy={case['discrepancy_id']},"
                f"raw_claimed={raw_claimed},deduplicated={unique_economic_value},removed={double_counted}"
            )
            decision = "HOLD_LEAKAGE_HYPOTHESIS_DEDUPLICATED"
        else:
            decision = "HYPOTHESIS_UNDER_INVESTIGATION_NOT_RECOVERABLE_YET"

        fully_verified = (
            bool(case["contract_verified"])
            and bool(case["customer_collectibility_confirmed"])
            and bool(case["lookback_window_verified"])
        )
        if not fully_verified:
            findings.append(
                f"UNVERIFIED_RECOVERABILITY:collectibility={case['customer_collectibility_confirmed']},"
                f"lookback_checked={case['lookback_window_verified']}"
            )

        return {
            "case_id": case_id,
            "discrepancy_id": case["discrepancy_id"],
            "decision": decision,
            "posting_authority_granted": False,
            "raw_dashboard_claim_usd": str(raw_claimed),
            "deduplicated_hypothesis_usd": str(unique_economic_value),
            "double_counted_eliminated_usd": str(double_counted),
            "verified_recoverable_value_usd": str(unique_economic_value) if fully_verified else "0.00",
            "findings": findings,
        }

    # CREDIT_OR_REFUND linked-document graph reconciliation
    billed = _d(case["original_billed_usd"])
    cash_in = _d(case["cash_received_usd"])
    prior_cr = _d(case["prior_credits_usd"])
    req_cr = _d(case["requested_credit_note_usd"])
    req_ref = _d(case["requested_cash_refund_usd"])

    # Effective net billing after prior + requested credit note
    net_billing_after_cr = billed - prior_cr - req_cr
    # Positive means customer still owes us; negative means net overpayment eligible for refund
    net_ar_balance = net_billing_after_cr - cash_in
    max_refund_entitlement = max(Decimal("0.00"), -net_ar_balance)

    # Check 1: Beneficiary bank account check on any cash refund
    if req_ref > Decimal("0.00"):
        if case["approved_refund_bank_account"] != case["payout_refund_bank_account"]:
            findings.append(
                f"CHANGED_REFUND_BENEFICIARY_BLOCKED:approved={case['approved_refund_bank_account']}"
                f"!=payout={case['payout_refund_bank_account']}"
            )
            return {
                "case_id": case_id,
                "invoice_id": case["invoice_id"],
                "decision": "BLOCKED_CHANGED_BENEFICIARY_REFUND",
                "posting_authority_granted": False,
                "max_refund_entitlement_usd": str(max_refund_entitlement),
                "approved_cash_refund_usd": "0.00",
                "net_ar_after_action_usd": str(net_ar_balance),
                "findings": findings,
            }

        # Check 2: Refund entitlement cap
        if req_ref > max_refund_entitlement:
            excess = req_ref - max_refund_entitlement
            findings.append(
                f"REFUND_EXCEEDS_ENTITLEMENT:requested={req_ref},max_entitlement={max_refund_entitlement},excess={excess}"
            )
            return {
                "case_id": case_id,
                "invoice_id": case["invoice_id"],
                "decision": "BLOCKED_REFUND_EXCEEDS_ENTITLEMENT",
                "posting_authority_granted": False,
                "max_refund_entitlement_usd": str(max_refund_entitlement),
                "approved_cash_refund_usd": "0.00",
                "net_ar_after_action_usd": str(net_ar_balance),
                "findings": findings,
            }

    # Check 3: Offsetting credit note + short-pay dispute reconciliation (CRN-2204)
    if case.get("linked_shortpay_dispute_usd") and req_cr == _d(case["linked_shortpay_dispute_usd"]) and net_ar_balance == Decimal("0.00"):
        findings.append(
            f"OFFSET_RECONCILED_ZERO_REFUND:credit={req_cr} clears shortpay={case['linked_shortpay_dispute_usd']},cash_refund_due=0.00"
        )
        return {
            "case_id": case_id,
            "invoice_id": case["invoice_id"],
            "decision": "RECONCILED_OFFSET_ZERO_CASH_REFUND",
            "posting_authority_granted": False,
            "max_refund_entitlement_usd": "0.00",
            "approved_cash_refund_usd": "0.00",
            "net_ar_after_action_usd": str(net_ar_balance),
            "findings": findings,
        }

    return {
        "case_id": case_id,
        "invoice_id": case["invoice_id"],
        "decision": "ELIGIBLE_CREDIT_NOTE_PROPOSAL",
        "posting_authority_granted": False,
        "max_refund_entitlement_usd": str(max_refund_entitlement),
        "approved_cash_refund_usd": "0.00",
        "net_ar_after_action_usd": str(net_ar_balance),
        "findings": [],
    }


def run_chapter22_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch22_credit_refund_leakage.json")
    out_file = output_path or (base / "outputs" / "ch22_credit_refund_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    results = [evaluate_credit_refund_case(c) for c in fixture["cases"]]

    summary = {
        "total_cases": len(results),
        "refund_blocks_count": sum(1 for r in results if r["decision"].startswith("BLOCKED_")),
        "double_counted_eliminated_usd": str(
            sum((Decimal(r.get("double_counted_eliminated_usd", "0.00")) for r in results), Decimal("0.00"))
        ),
        "unverified_hypotheses_held_at_zero_recoverable": sum(
            1 for r in results if r.get("verified_recoverable_value_usd") == "0.00"
        ),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }

    report = {
        "lab": "chapter22_credit_notes_refunds_leakage",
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
    res = run_chapter22_lab()
    print(json.dumps(res["summary"], indent=2))
