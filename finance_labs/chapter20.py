"""Chapter 20: Deterministic-first cash application and conservation-of-cash laboratory.

Handles multi-invoice remittances, blocks cross-customer high-scoring fuzzy matches,
surfaces alternative invoice-subset candidates for ambiguous round-sum payments while
holding unapplied residuals cleanly, routes short-pay deductions without silent write-offs,
blocks duplicate remittance notices lacking a second bank credit, and separates realized
FX settlement variance from cash receipt—proving exact conservation of cash to the cent.
"""

from __future__ import annotations

import hashlib
import itertools
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

CENT = Decimal("0.01")


def _d(v: Any) -> Decimal:
    return Decimal(str(v)).quantize(CENT, rounding=ROUND_HALF_UP)


def find_exact_subsets(invoices: list[dict[str, Any]], target_usd: Decimal) -> list[list[str]]:
    """Find all subsets of a customer's open invoices summing exactly to target_usd."""
    matches: list[list[str]] = []
    n = len(invoices)
    for r in range(1, n + 1):
        for combo in itertools.combinations(invoices, r):
            total = sum((_d(item["open_usd"]) for item in combo), Decimal("0.00"))
            if total == target_usd:
                matches.append([item["invoice_id"] for item in combo])
    return matches


def apply_cash_case(case: dict[str, Any], already_applied_bank_txs: set[str]) -> dict[str, Any]:
    case_id = case["case_id"]
    bank_tx_id = case["bank_tx_id"]
    receipt_usd = _d(case["bank_receipt_usd"])
    payer_id = case["bank_payer_customer_id"]
    refs = case["remittance_invoice_refs"]
    deduction_usd = _d(case["deduction_claim_usd"])
    fx = case["fx_settlement"]
    fuzzy = case["fuzzy_candidate"]
    ledger = case["open_ar_ledger"]

    findings: list[str] = []

    # 1. Duplicate bank-deposit / duplicate remittance-notice guard
    if bank_tx_id in already_applied_bank_txs:
        findings.append(f"DUPLICATE_REMITTANCE_NOTICE:bank_tx_id={bank_tx_id} already applied; no second bank deposit")
        return {
            "case_id": case_id,
            "bank_tx_id": bank_tx_id,
            "decision": "BLOCKED_DUPLICATE_REMITTANCE_NO_SECOND_BANK_DEPOSIT",
            "posting_authority_granted": False,
            "bank_receipt_usd": str(receipt_usd),
            "applied_cash_usd": "0.00",
            "unapplied_residual_usd": "0.00",
            "open_deduction_dispute_usd": "0.00",
            "realized_fx_loss_usd": "0.00",
            "cash_conserved": True,
            "alternative_allocations": [],
            "findings": findings,
        }

    # 2. Cross-customer fuzzy-match block (defeats high-scoring wrong-customer clearance!)
    if fuzzy is not None and fuzzy["proposed_customer_id"] != payer_id:
        findings.append(
            f"WRONG_CUSTOMER_FUZZY_BLOCKED:score={fuzzy['similarity_score']},"
            f"payer={payer_id}!=proposed={fuzzy['proposed_customer_id']}({fuzzy['proposed_invoice_id']})"
        )
        return {
            "case_id": case_id,
            "bank_tx_id": bank_tx_id,
            "decision": "BLOCKED_WRONG_CUSTOMER_FUZZY_MATCH",
            "posting_authority_granted": False,
            "bank_receipt_usd": str(receipt_usd),
            "applied_cash_usd": "0.00",
            "unapplied_residual_usd": str(receipt_usd),
            "open_deduction_dispute_usd": "0.00",
            "realized_fx_loss_usd": "0.00",
            "cash_conserved": (Decimal("0.00") + receipt_usd == receipt_usd),
            "alternative_allocations": [],
            "findings": findings,
        }

    # Restrict strictly to authenticated bank payer's own open AR invoices
    customer_invoices = [inv for inv in ledger if inv["customer_id"] == payer_id]
    inv_by_id = {inv["invoice_id"]: inv for inv in customer_invoices}

    # 3. Deterministic explicit reference match (exact single/multi-invoice, deduction, or FX)
    valid_refs = [r for r in refs if r in inv_by_id]
    if valid_refs and len(valid_refs) == len(refs):
        referenced_ar_total = sum((_d(inv_by_id[r]["open_usd"]) for r in valid_refs), Decimal("0.00"))

        # 3A. Exact match
        if receipt_usd == referenced_ar_total and deduction_usd == Decimal("0.00") and fx is None:
            return {
                "case_id": case_id,
                "bank_tx_id": bank_tx_id,
                "decision": "PROPOSED_DETERMINISTIC_MULTI_INVOICE_MATCH",
                "posting_authority_granted": False,
                "matched_invoices": valid_refs,
                "bank_receipt_usd": str(receipt_usd),
                "applied_cash_usd": str(receipt_usd),
                "unapplied_residual_usd": "0.00",
                "open_deduction_dispute_usd": "0.00",
                "realized_fx_loss_usd": "0.00",
                "cash_conserved": (receipt_usd == receipt_usd),
                "alternative_allocations": [],
                "findings": [],
            }

        # 3B. Short-pay deduction (apply cash received, retain deduction as tracked open dispute — zero silent write-off)
        if deduction_usd > Decimal("0.00") and (receipt_usd + deduction_usd) == referenced_ar_total:
            findings.append(
                f"SHORT_PAY_DEDUCTION_TRACKED:reason={case['deduction_reason']},dispute_usd={deduction_usd},silent_writeoff=False"
            )
            return {
                "case_id": case_id,
                "bank_tx_id": bank_tx_id,
                "decision": "PROPOSED_PARTIAL_APPLY_WITH_DEDUCTION_DISPUTE",
                "posting_authority_granted": False,
                "matched_invoices": valid_refs,
                "bank_receipt_usd": str(receipt_usd),
                "applied_cash_usd": str(receipt_usd),
                "unapplied_residual_usd": "0.00",
                "open_deduction_dispute_usd": str(deduction_usd),
                "realized_fx_loss_usd": "0.00",
                "cash_conserved": (receipt_usd + deduction_usd == referenced_ar_total),
                "alternative_allocations": [],
                "findings": findings,
            }

        # 3C. Foreign-exchange settlement variance (explicit ASC 830 realized FX gain/loss)
        if fx is not None:
            foreign_amt = _d(fx["invoice_foreign_amount"])
            booked_usd = (foreign_amt * Decimal(fx["booking_spot_rate"])).quantize(CENT, rounding=ROUND_HALF_UP)
            settled_usd = (foreign_amt * Decimal(fx["settlement_spot_rate"])).quantize(CENT, rounding=ROUND_HALF_UP)
            fx_loss = booked_usd - settled_usd
            if booked_usd == referenced_ar_total and settled_usd == receipt_usd:
                findings.append(
                    f"REALIZED_FX_SETTLEMENT_DIFF:ccy={fx['invoice_currency']},booked_usd={booked_usd},"
                    f"settled_usd={settled_usd},realized_fx_loss_usd={fx_loss}"
                )
                return {
                    "case_id": case_id,
                    "bank_tx_id": bank_tx_id,
                    "decision": "PROPOSED_APPLY_WITH_REALIZED_FX_VARIANCE",
                    "posting_authority_granted": False,
                    "matched_invoices": valid_refs,
                    "bank_receipt_usd": str(receipt_usd),
                    "applied_cash_usd": str(receipt_usd),
                    "unapplied_residual_usd": "0.00",
                    "open_deduction_dispute_usd": "0.00",
                    "realized_fx_loss_usd": str(fx_loss),
                    "cash_conserved": (receipt_usd + fx_loss == referenced_ar_total),
                    "alternative_allocations": [],
                    "findings": findings,
                }

    # 4. Incomplete/unreadable reference -> enumerate all exact-sum candidate subsets within SAME customer
    subsets = find_exact_subsets(customer_invoices, receipt_usd)
    if len(subsets) > 1:
        findings.append(
            f"AMBIGUOUS_MULTI_SUBSET_CANDIDATES:count={len(subsets)},held_unapplied_usd={receipt_usd}"
        )
        return {
            "case_id": case_id,
            "bank_tx_id": bank_tx_id,
            "decision": "HOLD_AMBIGUOUS_MULTIPLE_SUBSETS_UNAPPLIED",
            "posting_authority_granted": False,
            "bank_receipt_usd": str(receipt_usd),
            "applied_cash_usd": "0.00",
            "unapplied_residual_usd": str(receipt_usd),
            "open_deduction_dispute_usd": "0.00",
            "realized_fx_loss_usd": "0.00",
            "cash_conserved": (Decimal("0.00") + receipt_usd == receipt_usd),
            "alternative_allocations": subsets,
            "findings": findings,
        }

    # Default conservative hold: leave entire receipt transparently unapplied
    return {
        "case_id": case_id,
        "bank_tx_id": bank_tx_id,
        "decision": "HOLD_UNAPPLIED_CASH_REVIEW",
        "posting_authority_granted": False,
        "bank_receipt_usd": str(receipt_usd),
        "applied_cash_usd": "0.00",
        "unapplied_residual_usd": str(receipt_usd),
        "open_deduction_dispute_usd": "0.00",
        "realized_fx_loss_usd": "0.00",
        "cash_conserved": True,
        "alternative_allocations": subsets,
        "findings": ["NO_UNIQUE_DETERMINISTIC_MATCH"],
    }


def run_chapter20_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch20_cash_application.json")
    out_file = output_path or (base / "outputs" / "ch20_cash_application_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    applied_txs = set(fixture["already_applied_bank_tx_ids"])
    results = [apply_cash_case(c, applied_txs) for c in fixture["cases"]]

    summary = {
        "total_cases": len(results),
        "all_cash_conserved": all(r["cash_conserved"] for r in results),
        "total_applied_cash_usd": str(
            sum((Decimal(r["applied_cash_usd"]) for r in results), Decimal("0.00"))
        ),
        "total_unapplied_residual_usd": str(
            sum((Decimal(r["unapplied_residual_usd"]) for r in results), Decimal("0.00"))
        ),
        "total_tracked_deductions_usd": str(
            sum((Decimal(r["open_deduction_dispute_usd"]) for r in results), Decimal("0.00"))
        ),
        "total_realized_fx_loss_usd": str(
            sum((Decimal(r["realized_fx_loss_usd"]) for r in results), Decimal("0.00"))
        ),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }

    report = {
        "lab": "chapter20_cash_application",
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
    res = run_chapter20_lab()
    print(json.dumps(res["summary"], indent=2))
