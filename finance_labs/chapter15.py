"""Chapter 15: Exact-Decimal invoice arithmetic reconciliation laboratory.

Demonstrates independent recomputation of line extensions, subtotals,
line-vs-header tax rounding policies, duplicate-tax detection, non-finite
value blocking, and source-total disagreement detection (catching models
that rewrite both lines and totals to pass naive self-consistency).

All scenarios use fictional USD teaching data and never grant ERP posting authority.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, ROUND_HALF_UP
from pathlib import Path
from typing import Any

CENT = Decimal("0.01")
ROUNDING_MAP = {
    "ROUND_HALF_UP": ROUND_HALF_UP,
    "ROUND_HALF_EVEN": ROUND_HALF_EVEN,
}


def parse_finite_decimal(raw: Any, field_name: str) -> Decimal:
    """Parse a strict finite Decimal from a string or int, rejecting floats and NaN/Inf."""
    if isinstance(raw, float):
        raise ValueError(f"BINARY_FLOAT_REJECTED:{field_name}")
    if raw is None or isinstance(raw, bool):
        raise ValueError(f"INVALID_NUMERIC:{field_name}")
    text = str(raw).strip()
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"UNPARSEABLE_DECIMAL:{field_name}='{text}'") from exc
    if not value.is_finite():
        raise ValueError(f"NON_FINITE_NUMERIC:{field_name}='{text}'")
    return value


def quantize_money(value: Decimal, mode_name: str = "ROUND_HALF_UP") -> Decimal:
    mode = ROUNDING_MAP.get(mode_name)
    if mode is None:
        raise ValueError(f"UNSUPPORTED_ROUNDING_MODE:{mode_name}")
    return value.quantize(CENT, rounding=mode)


def reconcile_invoice_case(case: dict[str, Any]) -> dict[str, Any]:
    """Deterministically reconcile an extracted invoice against independent source totals."""
    case_id = case["case_id"]
    doc_id = case["doc_id"]
    policy = case["rounding_policy"]
    level = policy["level"]
    rounding_mode = policy["mode"]
    source = case["independent_source_evidence"]
    payload = case["extracted_payload"]

    findings: list[str] = []

    # 1. Verify document version SHA-256 hash matches immutable source evidence
    if payload["source_document_sha256"] != source["document_sha256"]:
        findings.append("DOCUMENT_VERSION_HASH_MISMATCH")

    # 2. Parse all header & source numeric fields strictly as finite Decimals
    try:
        src_subtotal = parse_finite_decimal(source["printed_subtotal_span"]["amount"], "source_subtotal")
        src_tax = parse_finite_decimal(source["printed_tax_span"]["amount"], "source_tax")
        src_freight = parse_finite_decimal(source["printed_freight_span"]["amount"], "source_freight")
        src_total = parse_finite_decimal(source["printed_total_span"]["amount"], "source_total")

        ext_subtotal = parse_finite_decimal(payload["extracted_subtotal"], "extracted_subtotal")
        ext_tax = parse_finite_decimal(payload["extracted_tax"], "extracted_tax")
        ext_freight = parse_finite_decimal(payload["extracted_freight"], "extracted_freight")
        ext_discount = parse_finite_decimal(payload["extracted_discount"], "extracted_discount")
        ext_total = parse_finite_decimal(payload["extracted_total"], "extracted_total")
        header_tax_rate = parse_finite_decimal(payload["header_tax_rate"], "header_tax_rate")
    except ValueError as err:
        return {
            "case_id": case_id,
            "doc_id": doc_id,
            "decision": "BLOCKED_NON_FINITE_NUMERIC",
            "posting_authority_granted": False,
            "findings": [str(err)],
            "computed": None,
        }

    # 3. Independently recompute each line extension (qty * unit_price) and line taxes
    recomputed_net_subtotal = Decimal("0.00")
    recomputed_taxable_base = Decimal("0.00")
    recomputed_line_tax_sum = Decimal("0.00")
    extracted_line_tax_sum = Decimal("0.00")
    has_explicit_line_taxes = False
    line_extension_errors: list[str] = []

    for line in payload["lines"]:
        line_no = line["line_no"]
        try:
            qty = parse_finite_decimal(line["qty"], f"line_{line_no}_qty")
            unit_price = parse_finite_decimal(line["unit_price"], f"line_{line_no}_unit_price")
            ext_line_amt = parse_finite_decimal(line["line_amount"], f"line_{line_no}_amount")
            line_tax_rate = parse_finite_decimal(line["tax_rate"], f"line_{line_no}_tax_rate")
            ext_line_tax = (
                parse_finite_decimal(line["line_tax"], f"line_{line_no}_tax")
                if line.get("line_tax") is not None
                else None
            )
        except ValueError as err:
            return {
                "case_id": case_id,
                "doc_id": doc_id,
                "decision": "BLOCKED_NON_FINITE_NUMERIC",
                "posting_authority_granted": False,
                "findings": [str(err)],
                "computed": None,
            }

        expected_line_amt = quantize_money(qty * unit_price, rounding_mode)
        if ext_line_amt != expected_line_amt:
            diff = ext_line_amt - expected_line_amt
            ratio = (ext_line_amt / expected_line_amt) if expected_line_amt != 0 else None
            tag = "DECIMAL_SHIFT_10X" if ratio in (Decimal("10"), Decimal("0.1")) else "LINE_EXTENSION_MISMATCH"
            line_extension_errors.append(
                f"{tag}:line_{line_no}:expected={expected_line_amt},extracted={ext_line_amt},diff={diff}"
            )

        recomputed_net_subtotal += expected_line_amt
        if line.get("taxable"):
            recomputed_taxable_base += expected_line_amt
            expected_ltax = quantize_money(expected_line_amt * line_tax_rate, rounding_mode)
            recomputed_line_tax_sum += expected_ltax
        if ext_line_tax is not None:
            has_explicit_line_taxes = True
            extracted_line_tax_sum += ext_line_tax

    findings.extend(line_extension_errors)

    # 4. Compute both header-level tax and line-level tax explicitly
    header_level_tax = quantize_money(recomputed_taxable_base * header_tax_rate, rounding_mode)
    line_level_tax = recomputed_line_tax_sum
    expected_tax_under_policy = line_level_tax if level == "LINE" else header_level_tax
    rounding_level_delta = line_level_tax - header_level_tax

    # 5. Check duplicate tax (e.g. extracted_subtotal already embeds line tax + header tax added again)
    duplicate_tax_detected = False
    if (
        has_explicit_line_taxes
        and ext_subtotal == (recomputed_net_subtotal + extracted_line_tax_sum)
        and ext_tax == extracted_line_tax_sum
        and ext_tax > Decimal("0.00")
    ):
        duplicate_tax_detected = True
        findings.append(
            f"DUPLICATE_TAX_APPLIED:line_tax_sum={extracted_line_tax_sum},header_tax={ext_tax},overstatement={ext_tax}"
        )

    # 6. Check extracted lines vs independent printed source subtotal (catches omitted page-2 lines)
    subtotal_vs_source_diff = recomputed_net_subtotal - src_subtotal
    if subtotal_vs_source_diff != Decimal("0.00") and not line_extension_errors:
        findings.append(
            f"OMITTED_OR_MISMATCHED_LINES:recomputed_lines={recomputed_net_subtotal},source_subtotal={src_subtotal},diff={subtotal_vs_source_diff}"
        )

    # 7. Check internal model self-consistency vs independent printed source total
    internal_self_consistent = (
        (ext_subtotal + ext_tax + ext_freight - ext_discount) == ext_total
        and sum((parse_finite_decimal(l["line_amount"], "la") for l in payload["lines"]), Decimal("0.00")) == ext_subtotal
    )
    source_total_diff = ext_total - src_total
    if source_total_diff != Decimal("0.00") and not duplicate_tax_detected and not line_extension_errors:
        findings.append(
            f"SOURCE_TOTAL_DISAGREEMENT:extracted_total={ext_total},source_total={src_total},diff={source_total_diff},model_internally_consistent={internal_self_consistent}"
        )

    # 8. Independent recomputed grand total under documented policy
    recomputed_total = recomputed_net_subtotal + expected_tax_under_policy + src_freight - ext_discount
    if recomputed_total != src_total and not findings:
        findings.append(
            f"INDEPENDENT_TOTAL_MISMATCH:recomputed_total={recomputed_total},source_total={src_total}"
        )

    # 9. Classify decision deterministically
    if line_extension_errors:
        decision = "BLOCKED_LINE_EXTENSION_DECIMAL_SHIFT"
    elif duplicate_tax_detected:
        decision = "BLOCKED_DUPLICATE_TAX"
    elif any(f.startswith("SOURCE_TOTAL_DISAGREEMENT") for f in findings):
        decision = "BLOCKED_SOURCE_TOTAL_DISAGREEMENT"
    elif any(f.startswith("OMITTED_OR_MISMATCHED_LINES") for f in findings):
        decision = "BLOCKED_OMITTED_OR_MISMATCHED_LINES"
    elif findings:
        decision = "BLOCKED_ARITHMETIC_DISCREPANCY"
    elif rounding_level_delta != Decimal("0.00"):
        decision = "RECONCILED_WITH_DOCUMENTED_ROUNDING_POLICY"
    else:
        decision = "RECONCILED_ELIGIBLE_FOR_MATCH"

    return {
        "case_id": case_id,
        "doc_id": doc_id,
        "decision": decision,
        "posting_authority_granted": False,
        "rounding_policy_applied": f"{level}_{rounding_mode}",
        "model_internally_consistent": internal_self_consistent,
        "findings": findings,
        "computed": {
            "recomputed_net_subtotal": str(recomputed_net_subtotal),
            "source_printed_subtotal": str(src_subtotal),
            "header_level_tax": str(header_level_tax),
            "line_level_tax": str(line_level_tax),
            "expected_tax_under_policy": str(expected_tax_under_policy),
            "rounding_level_delta_line_minus_header": str(rounding_level_delta),
            "recomputed_total_under_policy": str(recomputed_total),
            "extracted_total": str(ext_total),
            "source_printed_total": str(src_total),
        },
    }


def run_chapter15_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch15_reconciliation_cases.json")
    out_file = output_path or (base / "outputs" / "ch15_reconciliation_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    results = [reconcile_invoice_case(c) for c in fixture["cases"]]

    summary = {
        "total_cases": len(results),
        "reconciled_clean": sum(1 for r in results if r["decision"] == "RECONCILED_ELIGIBLE_FOR_MATCH"),
        "reconciled_with_documented_rounding": sum(
            1 for r in results if r["decision"] == "RECONCILED_WITH_DOCUMENTED_ROUNDING_POLICY"
        ),
        "blocked_discrepancies": sum(1 for r in results if r["decision"].startswith("BLOCKED_")),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }

    report = {
        "lab": "chapter15_amounts_that_reconcile",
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
    res = run_chapter15_lab()
    print(json.dumps(res["summary"], indent=2))
