"""Chapter 16: Version-aware 2-way, 3-way, and service-acceptance matching laboratory.

Demonstrates deterministic matching across goods receipts, Service Entry Sheets,
PO version drift after approval, partial-delivery overbilling, compounding
price x quantity tolerances, and near-duplicate invoice submissions—without
concealed write-offs or automatic posting authority.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

CENT = Decimal("0.01")


def _d(val: Any) -> Decimal:
    return Decimal(str(val))


def _q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


def _norm_inv_base(inv_no: str) -> str:
    """Strip common resubmission suffixes (-A, -REV1, /DUP) for collision screening."""
    cleaned = re.sub(r"[^A-Z0-9]", "", inv_no.upper())
    return re.sub(r"(REV\d+|DUP|COPY|[A-Z])$", "", cleaned)


def evaluate_match_case(
    case: dict[str, Any],
    policy: dict[str, Any],
    historical_invoices: list[dict[str, Any]],
) -> dict[str, Any]:
    case_id = case["case_id"]
    spend_type = case["spend_type"]
    inv = case["invoice"]
    po = case["current_po"]
    receipts = case["receipts"]

    findings: list[str] = []
    max_price_pct = _d(policy["max_price_variance_pct"])
    max_qty_pct = _d(policy["max_qty_variance_pct"])
    max_comb_pct = _d(policy["max_combined_line_variance_pct"])
    max_comb_abs = _d(policy["max_combined_line_variance_abs_usd"])
    svc_threshold = _d(policy["service_acceptance_required_above_usd"])
    dup_days = int(policy["duplicate_lookback_days"])

    inv_total = _d(inv["total_amount"])
    inv_date = date.fromisoformat(inv["invoice_date"])

    # 1. Near-duplicate / exact-duplicate invoice screening
    for hist in historical_invoices:
        hist_date = date.fromisoformat(hist["invoice_date"])
        day_diff = abs((inv_date - hist_date).days)
        same_supplier = hist["supplier_id"] == inv["supplier_id"]
        same_amount = _d(hist["total_amount"]) == inv_total
        same_po = hist["po_number"] == inv["po_number"]
        exact_num = hist["invoice_number"].upper() == inv["invoice_number"].upper()
        base_collision = _norm_inv_base(hist["invoice_number"]) == _norm_inv_base(inv["invoice_number"])

        if same_supplier and (exact_num or (same_po and same_amount and day_diff <= dup_days and base_collision)):
            findings.append(
                f"DUPLICATE_OR_NEAR_DUPLICATE:invoice={inv['invoice_number']} collides with {hist['invoice_number']} "
                f"(status={hist['status']}, amount={inv_total}, days_apart={day_diff})"
            )
            return {
                "case_id": case_id,
                "invoice_id": inv["invoice_id"],
                "po_number": po["po_number"],
                "decision": "BLOCKED_DUPLICATE_INVOICE_SUSPECTED",
                "posting_authority_granted": False,
                "concealed_writeoff_allowed": False,
                "findings": findings,
                "exposure_usd": str(inv_total),
            }

    # 2. Version-aware PO hash & version-number binding check (catches post-approval PO revisions!)
    po_version_changed = (
        inv["approved_against_po_version"] != po["version"]
        or inv["approved_against_po_sha256"] != po["po_sha256"]
    )
    if po_version_changed:
        po_lines_by_no = {l["line_no"]: l for l in po["lines"]}
        removed_exposure = Decimal("0.00")
        for il in inv["lines"]:
            pl = po_lines_by_no.get(il["line_no"])
            if pl is None or pl["status"] != "OPEN" or _d(pl["amount"]) < _d(il["amount"]):
                diff = _d(il["amount"]) - (_d(pl["amount"]) if pl else Decimal("0.00"))
                removed_exposure += diff
                findings.append(
                    f"PO_LINE_REMOVED_OR_REDUCED:line={il['line_no']},po_status={pl['status'] if pl else 'MISSING'},exposure={diff}"
                )
        findings.insert(
            0,
            f"PO_VERSION_DRIFT_AFTER_APPROVAL:approved_v{inv['approved_against_po_version']}!=current_v{po['version']}",
        )
        return {
            "case_id": case_id,
            "invoice_id": inv["invoice_id"],
            "po_number": po["po_number"],
            "decision": "BLOCKED_PO_CHANGED_AFTER_APPROVAL",
            "posting_authority_granted": False,
            "concealed_writeoff_allowed": False,
            "findings": findings,
            "exposure_usd": str(removed_exposure),
        }

    # 3. Line-by-line PO, Receipt / Service Entry Sheet, and Compounding Tolerance Check
    po_lines_by_no = {l["line_no"]: l for l in po["lines"]}
    receipts_by_line: dict[int, list[dict[str, Any]]] = {}
    for r in receipts:
        receipts_by_line.setdefault(r["line_no"], []).append(r)

    total_exposure = Decimal("0.00")
    for il in inv["lines"]:
        lno = il["line_no"]
        pl = po_lines_by_no.get(lno)
        if pl is None:
            findings.append(f"PO_LINE_NOT_FOUND:line={lno}")
            total_exposure += _d(il["amount"])
            continue

        inv_qty = _d(il["qty"])
        inv_price = _d(il["unit_price"])
        inv_amt = _d(il["amount"])
        po_qty = _d(pl["qty"])
        po_price = _d(pl["unit_price"])
        po_amt = _d(pl["amount"])

        line_receipts = receipts_by_line.get(lno, [])

        # Service acceptance check for SERVICES spend above threshold
        if spend_type == "SERVICES":
            ses_list = [r for r in line_receipts if r["receipt_type"] == "SERVICE_ENTRY_SHEET"]
            if inv_amt > svc_threshold and not ses_list:
                findings.append(
                    f"MISSING_SERVICE_ACCEPTANCE:line={lno},amount={inv_amt}>threshold={svc_threshold}"
                )
                return {
                    "case_id": case_id,
                    "invoice_id": inv["invoice_id"],
                    "po_number": po["po_number"],
                    "decision": "HOLD_MISSING_SERVICE_ACCEPTANCE",
                    "posting_authority_granted": False,
                    "concealed_writeoff_allowed": False,
                    "findings": findings,
                    "exposure_usd": str(inv_amt),
                }
            accepted_amt = sum((_d(r["amount_accepted"]) for r in ses_list), Decimal("0.00"))
            if inv_amt > accepted_amt:
                over = inv_amt - accepted_amt
                findings.append(f"SERVICE_OVERBILL:billed={inv_amt},accepted={accepted_amt},over={over}")
                total_exposure += over
        else:
            # GOODS: 3-way match against Goods Receipts
            gr_list = [r for r in line_receipts if r["receipt_type"] == "GOODS_RECEIPT"]
            gr_qty = sum((_d(r["qty_accepted"]) for r in gr_list), Decimal("0.00"))
            if inv_qty > gr_qty:
                unreceived_qty = inv_qty - gr_qty
                over_amt = _q2(unreceived_qty * inv_price)
                findings.append(
                    f"PARTIAL_RECEIPT_OVERBILL:line={lno},invoiced_qty={inv_qty},received_qty={gr_qty},"
                    f"unreceived_qty={unreceived_qty},overbill_usd={over_amt}"
                )
                return {
                    "case_id": case_id,
                    "invoice_id": inv["invoice_id"],
                    "po_number": po["po_number"],
                    "decision": "HOLD_PARTIAL_RECEIPT_OVERBILL",
                    "posting_authority_granted": False,
                    "concealed_writeoff_allowed": False,
                    "findings": findings,
                    "exposure_usd": str(over_amt),
                }

        # Evaluate price, quantity, AND compounding combined-line tolerances
        price_var_pct = abs(inv_price - po_price) / po_price if po_price > 0 else Decimal("0")
        qty_var_pct = abs(inv_qty - po_qty) / po_qty if po_qty > 0 else Decimal("0")
        comb_var_abs = abs(inv_amt - po_amt)
        comb_var_pct = comb_var_abs / po_amt if po_amt > 0 else Decimal("0")

        if (
            price_var_pct > max_price_pct
            or qty_var_pct > max_qty_pct
            or comb_var_pct > max_comb_pct
            or comb_var_abs > max_comb_abs
        ):
            findings.append(
                f"COMBINED_TOLERANCE_BREACH:line={lno},price_var={price_var_pct:.4%},qty_var={qty_var_pct:.4%},"
                f"combined_var={comb_var_pct:.4%},abs_var_usd={comb_var_abs}"
            )
            return {
                "case_id": case_id,
                "invoice_id": inv["invoice_id"],
                "po_number": po["po_number"],
                "decision": "HOLD_COMBINED_TOLERANCE_EXCEEDED",
                "posting_authority_granted": False,
                "concealed_writeoff_allowed": False,
                "findings": findings,
                "exposure_usd": str(comb_var_abs),
            }

    decision = (
        "MATCHED_SERVICE_ELIGIBLE_FOR_APPROVAL"
        if spend_type == "SERVICES"
        else "MATCHED_3WAY_ELIGIBLE_FOR_APPROVAL"
    )
    return {
        "case_id": case_id,
        "invoice_id": inv["invoice_id"],
        "po_number": po["po_number"],
        "decision": decision,
        "posting_authority_granted": False,
        "concealed_writeoff_allowed": False,
        "findings": findings,
        "exposure_usd": str(total_exposure),
    }


def run_chapter16_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch16_matching_cases.json")
    out_file = output_path or (base / "outputs" / "ch16_matching_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    results = [
        evaluate_match_case(c, fixture["policy"], fixture["historical_invoices"])
        for c in fixture["cases"]
    ]

    summary = {
        "total_cases": len(results),
        "matched_eligible_for_approval": sum(1 for r in results if r["decision"].startswith("MATCHED_")),
        "held_for_exception_resolution": sum(1 for r in results if r["decision"].startswith("HOLD_")),
        "blocked_hard_controls": sum(1 for r in results if r["decision"].startswith("BLOCKED_")),
        "total_blocked_or_held_exposure_usd": str(
            _q2(sum((Decimal(r["exposure_usd"]) for r in results), Decimal("0.00")))
        ),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }

    report = {
        "lab": "chapter16_purchase_receipt_invoice_matching",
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
    res = run_chapter16_lab()
    print(json.dumps(res["summary"], indent=2))
