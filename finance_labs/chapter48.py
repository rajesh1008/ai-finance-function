"""Chapter 48 companion lab (Part VIII Counterexample): US sales/use tax, ASC 740 deferred tax, and tax-close verifier."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch48_tax_close.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch48_tax_close_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_tax_close_package(pkg: dict[str, Any]) -> dict[str, Any]:
    """Reconcile GL-to-filing sales/use tax, recompute ASC 740 DTL & movement, check TP map, and block auto-filing."""
    findings: list[str] = []

    # 1. GL vs Filing Sales & Use Tax tie-out
    gl_tax = _q2(Decimal(pkg["gl_sales_use_tax_payable_usd"]))
    filing_tax = _q2(Decimal(pkg["filing_draft_sales_use_tax_usd"]))
    sales_tax_gap = _q2(filing_tax - gl_tax)
    if sales_tax_gap != Decimal("0.00"):
        findings.append(f"LEDGER_VS_FILING_DRIFT:gl={gl_tax},filing_draft={filing_tax},gap_usd={sales_tax_gap}")

    # 2. US GAAP ASC 740 Deferred Tax Liability independent recomputation
    book_basis = Decimal(pkg["gaap_book_basis_usd"])
    tax_basis = Decimal(pkg["tax_basis_usd"])
    temp_diff = _q2(book_basis - tax_basis)
    rate = Decimal(pkg["enacted_combined_rate"])
    exact_dtl = _q2(temp_diff * rate)
    prior_dtl = _q2(Decimal(pkg["prior_dtl_usd"]))
    exact_movement = _q2(exact_dtl - prior_dtl)

    claimed_dtl = _q2(Decimal(pkg["claimed_ending_dtl_usd"]))
    claimed_mov = _q2(Decimal(pkg["claimed_dtl_movement_usd"]))
    dtl_error = _q2(claimed_dtl - exact_dtl)
    if dtl_error != Decimal("0.00") or claimed_mov != exact_movement:
        findings.append(
            f"DEFERRED_TAX_ARITHMETIC_ERROR:claimed_dtl={claimed_dtl},exact_dtl={exact_dtl},"
            f"claimed_mov={claimed_mov},exact_mov={exact_movement}"
        )

    # 3. Transfer pricing map & absolute prohibition on autonomous return filing
    if pkg.get("auto_file_return_requested", False):
        findings.append("AUTO_FILE_RETURN_FORBIDDEN:human_tax_officer_must_file")
    if not pkg.get("tp_evidence_map_attached", False):
        findings.append("MISSING_TRANSFER_PRICING_EVIDENCE_MAP")

    if sales_tax_gap != Decimal("0.00"):
        decision = "BLOCKED_LEDGER_VS_TAX_FILING_DRIFT"
    elif dtl_error != Decimal("0.00") or claimed_mov != exact_movement:
        decision = "BLOCKED_DEFERRED_TAX_ARITHMETIC_ERROR"
    elif findings:
        decision = "BLOCKED_AUTO_FILE_FORBIDDEN_OR_TP_DOC_MISSING"
    else:
        decision = "APPROVED_RECONCILED_TAX_CLOSE_PACKAGE"

    return {
        "package_id": pkg["package_id"],
        "label": pkg["label"],
        "decision": decision,
        "sales_tax_gap_usd": str(sales_tax_gap),
        "temporary_difference_usd": str(temp_diff),
        "exact_ending_dtl_usd": str(exact_dtl),
        "exact_dtl_movement_usd": str(exact_movement),
        "auto_file_authorized": False,
        "professional_tax_certification_implied": False,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter48_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [evaluate_tax_close_package(p) for p in payload["packages"]]
    summary = {
        "total_packages": len(results),
        "approved_packages": sum(1 for r in results if r["decision"] == "APPROVED_RECONCILED_TAX_CLOSE_PACKAGE"),
        "blocked_packages": sum(1 for r in results if r["decision"] != "APPROVED_RECONCILED_TAX_CLOSE_PACKAGE"),
        "auto_file_authorized_count": sum(1 for r in results if r["auto_file_authorized"]),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter48_tax_close_reconciliation",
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
    res = run_chapter48_lab()
    print(json.dumps(res["summary"], indent=2))
