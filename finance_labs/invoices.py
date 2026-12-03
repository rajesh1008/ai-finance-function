"""Independent validation of synthetic extraction candidates.

The original source record and trusted vendor master are separate inputs.
Passing this validator only makes a proposal eligible for review, never payment.
"""

from dataclasses import dataclass
from .money import money, formatted


@dataclass(frozen=True)
class Invoice:
    supplier_id: str
    invoice_number: str
    currency: str
    net: str
    tax: str
    total: str
    bank_reference: str
    document_id: str
    memo: str = ""


@dataclass(frozen=True)
class SourceEvidence:
    document_id: str
    supplier_id: str
    invoice_number: str
    currency: str
    total: str
    version: str = "1"


def invoice_key(supplier_id: str, invoice_number: str) -> tuple[str, str]:
    # Deliberately narrow canonicalisation; supplier-specific policies need review.
    return supplier_id.strip().upper(), invoice_number.strip().upper()


def validate_invoice(
    candidate: Invoice,
    source: SourceEvidence,
    vendor_master: dict[str, str],
    already_recorded: set[tuple[str, str]],
) -> dict:
    issues: list[str] = []
    if not candidate.invoice_number.strip():
        issues.append("missing_invoice_number")
    if candidate.supplier_id not in vendor_master:
        issues.append("unknown_supplier")
    elif candidate.bank_reference != vendor_master[candidate.supplier_id]:
        issues.append("bank_reference_mismatch")
    if invoice_key(candidate.supplier_id, candidate.invoice_number) in already_recorded:
        issues.append("duplicate_invoice")
    for name in ("document_id", "supplier_id", "invoice_number", "currency"):
        if getattr(candidate, name) != getattr(source, name):
            issues.append(f"source_{name}_mismatch")
    computed_total = None
    try:
        net, tax, total = [money(getattr(candidate, f), candidate.currency)
                           for f in ("net", "tax", "total")]
        source_total = money(source.total, source.currency)
        computed_total = formatted(net + tax)
        if net + tax != total:
            issues.append("arithmetic_mismatch")
        if total != source_total:
            issues.append("source_total_mismatch")
    except ValueError as error:
        issues.append(str(error))
    return {
        "review_eligible": not issues,
        "issues": issues,
        "computed_total": computed_total,
        "may_post_or_pay": False,
    }
