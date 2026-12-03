"""Chapter 25: Journal lifecycle sandbox with evidence trail, template expiry, and reversal lineage.

Independently blocks:
1. Unbalanced journals (`sum(debits) != sum(credits)`),
2. Unsupported journals (missing immutable `evidence_pack_sha256`),
3. Expired recurring templates reused after the underlying obligation ended,
4. Misclassified accounting assertions (e.g., internal bank transfer credited to REVENUE),
5. Closed/locked accounting periods,
6. Self-approved journals (`preparer_id == approver_id`),
while linking clean accrual proposals to deterministic Day-1 auto-reversals (`posting_authority_granted: False`).
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any


def validate_journal_proposal(
    case: dict[str, Any],
    open_periods: set[str],
) -> dict[str, Any]:
    case_id = case["case_id"]
    debits = sum((Decimal(l["debit"]) for l in case["lines"]), Decimal("0.00"))
    credits = sum((Decimal(l["credit"]) for l in case["lines"]), Decimal("0.00"))
    findings: list[str] = []

    # 1. Arithmetic balance check
    if debits != credits or debits <= Decimal("0.00"):
        diff = debits - credits
        findings.append(f"UNBALANCED_JOURNAL:debits={debits},credits={credits},diff={diff}")
        return _result(case, "BLOCKED_UNBALANCED_JOURNAL", debits, credits, findings)

    # 2. Supporting workpaper evidence check
    if not case.get("evidence_pack_sha256"):
        findings.append("MISSING_EVIDENCE_PACK:evidence_pack_sha256 is null")
        return _result(case, "BLOCKED_MISSING_SUPPORTING_EVIDENCE", debits, credits, findings)

    # 3. Recurring template obligation-expiry check (Chapter 25 failure case!)
    tmpl = case.get("recurring_template")
    if tmpl is not None:
        acct_date = date.fromisoformat(case["accounting_date"])
        valid_until = date.fromisoformat(tmpl["obligation_valid_until"])
        if tmpl.get("obligation_status") != "ACTIVE" or acct_date > valid_until:
            findings.append(
                f"EXPIRED_RECURRING_TEMPLATE:template={tmpl['template_id']},status={tmpl['obligation_status']},"
                f"valid_until={tmpl['obligation_valid_until']},accounting_date={case['accounting_date']}"
            )
            return _result(case, "BLOCKED_EXPIRED_RECURRING_TEMPLATE", debits, credits, findings)

    # 4. Accounting assertion classification check (balanced != accounting-correct!)
    if case["underlying_event_type"] == "SAME_ENTITY_INTERNAL_TRANSFER":
        if any(l["account_class"] == "REVENUE" for l in case["lines"]):
            findings.append("MISCLASSIFIED_ASSERTION:SAME_ENTITY_INTERNAL_TRANSFER cannot credit REVENUE")
            return _result(case, "BLOCKED_MISCLASSIFIED_ACCOUNTING_ASSERTION", debits, credits, findings)

    # 5. Period-lock check
    if case["accounting_period"] not in open_periods:
        findings.append(f"CLOSED_PERIOD_LOCKED:period={case['accounting_period']} not in open_periods")
        return _result(case, "BLOCKED_CLOSED_PERIOD_VIOLATION", debits, credits, findings)

    # 6. Segregation of Duties check (preparer != approver)
    if case["preparer_id"] == case["approver_id"]:
        findings.append(f"SELF_APPROVAL_SOD_CONFLICT:actor={case['preparer_id']}")
        return _result(case, "BLOCKED_SELF_APPROVAL_SOD_VIOLATION", debits, credits, findings)

    return _result(case, "ELIGIBLE_JOURNAL_PROPOSAL_FOR_HUMAN_POSTING", debits, credits, findings)


def _result(
    case: dict[str, Any],
    decision: str,
    debits: Decimal,
    credits: Decimal,
    findings: list[str],
) -> dict[str, Any]:
    return {
        "case_id": case["case_id"],
        "journal_type": case["journal_type"],
        "accounting_period": case["accounting_period"],
        "decision": decision,
        "posting_authority_granted": False,
        "total_debits_usd": str(debits),
        "total_credits_usd": str(credits),
        "reversal_link_id": case.get("reversal_link_id"),
        "auto_reverse_period": case.get("auto_reverse_period"),
        "findings": findings,
    }


def run_chapter25_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch25_journal_proposals.json")
    out_file = output_path or (base / "outputs" / "ch25_journal_sandbox_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    open_periods = set(fixture["open_periods"])
    results = [validate_journal_proposal(c, open_periods) for c in fixture["cases"]]

    summary = {
        "total_cases": len(results),
        "eligible_proposals": sum(1 for r in results if r["decision"] == "ELIGIBLE_JOURNAL_PROPOSAL_FOR_HUMAN_POSTING"),
        "blocked_proposals": sum(1 for r in results if r["decision"].startswith("BLOCKED_")),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }

    report = {
        "lab": "chapter25_journals_with_evidence_trail",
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
    res = run_chapter25_lab()
    print(json.dumps(res["summary"], indent=2))
