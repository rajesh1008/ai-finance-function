"""Chapter 19: Contract-to-Bill, performance-obligation, and revenue-separation laboratory.

Separates contractual billing rights (Accounts Receivable) from revenue-recognition
satisfaction (Contract Asset / Deferred Revenue Contract Liability), rejects unsigned
contract amendments and disputed/unaccepted milestones, and enforces the variable-
consideration constraint—never granting automatic ERP billing or GL posting authority.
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


def evaluate_contract_billing(case: dict[str, Any]) -> dict[str, Any]:
    case_id = case["case_id"]
    bill_amt = _d(case["billing_amount_usd"])
    ob_val = _d(case["obligation_value_usd"])
    sat_pct = Decimal(str(case["performance_obligation_satisfied_pct"]))
    var_cons = _d(case["variable_consideration_usd"])
    ai_rev = _d(case["ai_proposed_revenue_usd"])

    findings: list[str] = []

    # 1. Executed & customer-signed contract gate
    if not case["contract_executed"] or not case["signed_by_customer"]:
        findings.append(
            f"UNSIGNED_CONTRACT_VERSION:version={case['contract_version']},executed={case['contract_executed']},"
            f"signed_by_customer={case['signed_by_customer']}"
        )
        return {
            "case_id": case_id,
            "contract_id": case["contract_id"],
            "decision": "BLOCKED_UNSIGNED_CONTRACT_AMENDMENT",
            "posting_authority_granted": False,
            "ar_bill_proposal_usd": "0.00",
            "recognized_revenue_candidate_usd": "0.00",
            "deferred_revenue_liability_usd": "0.00",
            "contract_asset_unbilled_usd": "0.00",
            "constrained_variable_consideration_usd": "0.00",
            "premature_revenue_blocked_usd": str(ai_rev),
            "findings": findings,
        }

    # 2. Disputed or unaccepted milestone gate (when billing is claimed on a delivery milestone)
    if case["milestone_disputed"] or (
        case["billing_right_triggered"] and not case["acceptance_evidence_id"]
    ):
        findings.append(
            f"MILESTONE_UNACCEPTED_OR_DISPUTED:disputed={case['milestone_disputed']},"
            f"acceptance_evidence_id={case['acceptance_evidence_id']}"
        )
        return {
            "case_id": case_id,
            "contract_id": case["contract_id"],
            "decision": "BLOCKED_DISPUTED_OR_UNACCEPTED_MILESTONE",
            "posting_authority_granted": False,
            "ar_bill_proposal_usd": "0.00",
            "recognized_revenue_candidate_usd": "0.00",
            "deferred_revenue_liability_usd": "0.00",
            "contract_asset_unbilled_usd": "0.00",
            "constrained_variable_consideration_usd": "0.00",
            "premature_revenue_blocked_usd": str(ai_rev),
            "findings": findings,
        }

    # 3. Variable-consideration constraint (high risk of significant reversal -> constrain to $0)
    if var_cons > Decimal("0.00") and case["significant_reversal_risk"]:
        findings.append(
            f"VARIABLE_CONSIDERATION_CONSTRAINED:claimed={var_cons},allowed=0.00,significant_reversal_risk=True"
        )
        return {
            "case_id": case_id,
            "contract_id": case["contract_id"],
            "decision": "HOLD_VARIABLE_CONSIDERATION_CONSTRAINED",
            "posting_authority_granted": False,
            "ar_bill_proposal_usd": "0.00",
            "recognized_revenue_candidate_usd": "0.00",
            "deferred_revenue_liability_usd": "0.00",
            "contract_asset_unbilled_usd": "0.00",
            "constrained_variable_consideration_usd": str(var_cons),
            "premature_revenue_blocked_usd": str(ai_rev),
            "findings": findings,
        }

    # 4. Separate Billing Right (AR) vs Performance Obligation Satisfaction (Revenue / Deferred / Unbilled)
    ar_bill = bill_amt if case["billing_right_triggered"] else Decimal("0.00")
    earned_rev = (ob_val * sat_pct).quantize(CENT, rounding=ROUND_HALF_UP)

    deferred_rev = max(Decimal("0.00"), ar_bill - earned_rev)
    contract_asset = max(Decimal("0.00"), earned_rev - ar_bill)
    premature_rev_blocked = max(Decimal("0.00"), ai_rev - earned_rev)

    if ar_bill > Decimal("0.00") and deferred_rev > Decimal("0.00"):
        findings.append(
            f"BILLING_NOT_REVENUE:ar_bill={ar_bill},earned_rev={earned_rev},"
            f"deferred_contract_liability={deferred_rev},ai_premature_rev_blocked={premature_rev_blocked}"
        )
        decision = "BILL_ELIGIBLE_DEFER_REVENUE_CONTRACT_LIABILITY"
    elif ar_bill == Decimal("0.00") and contract_asset > Decimal("0.00"):
        decision = "CONTRACT_ASSET_UNBILLED_REVENUE_CANDIDATE"
    else:
        decision = "BILLING_PROPOSAL_ELIGIBLE_AND_REV_SATISFIED"

    return {
        "case_id": case_id,
        "contract_id": case["contract_id"],
        "decision": decision,
        "posting_authority_granted": False,
        "ar_bill_proposal_usd": str(ar_bill),
        "recognized_revenue_candidate_usd": str(earned_rev),
        "deferred_revenue_liability_usd": str(deferred_rev),
        "contract_asset_unbilled_usd": str(contract_asset),
        "constrained_variable_consideration_usd": "0.00",
        "premature_revenue_blocked_usd": str(premature_rev_blocked),
        "findings": findings,
    }


def run_chapter19_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch19_contract_billing.json")
    out_file = output_path or (base / "outputs" / "ch19_contract_billing_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    results = [evaluate_contract_billing(c) for c in fixture["cases"]]

    summary = {
        "total_cases": len(results),
        "total_eligible_ar_billing_usd": str(
            sum((Decimal(r["ar_bill_proposal_usd"]) for r in results), Decimal("0.00"))
        ),
        "total_earned_revenue_candidates_usd": str(
            sum((Decimal(r["recognized_revenue_candidate_usd"]) for r in results), Decimal("0.00"))
        ),
        "total_deferred_revenue_liability_usd": str(
            sum((Decimal(r["deferred_revenue_liability_usd"]) for r in results), Decimal("0.00"))
        ),
        "total_contract_asset_unbilled_usd": str(
            sum((Decimal(r["contract_asset_unbilled_usd"]) for r in results), Decimal("0.00"))
        ),
        "total_premature_revenue_blocked_usd": str(
            sum((Decimal(r["premature_revenue_blocked_usd"]) for r in results), Decimal("0.00"))
        ),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }

    report = {
        "lab": "chapter19_from_contract_to_bill",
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
    res = run_chapter19_lab()
    print(json.dumps(res["summary"], indent=2))
