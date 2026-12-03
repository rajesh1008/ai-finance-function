"""Chapter 46 companion lab: Contract-versioned covenant calculator and non-executing treasury proposal state machine."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch46_covenant_treasury.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch46_covenant_treasury_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_treasury_proposal(
    prop: dict[str, Any],
    amendment: dict[str, str],
    fin: dict[str, str],
) -> dict[str, Any]:
    """Enforce contract-specific dated covenant rules, zero autonomous trading, fresh exposures, and ASC 815 docs."""
    findings: list[str] = []
    gross_debt = Decimal(fin["gross_debt_musd"])
    unr_cash = Decimal(fin["unrestricted_cash_musd"])
    ebitda = Decimal(fin["unadjusted_ebitda_musd"])

    # Compute true Amendment #2 contract-specific Net Leverage
    cash_net = min(unr_cash, Decimal(amendment["cash_netting_cap_musd"]))
    net_debt = _q2(gross_debt - cash_net)
    adj_ebitda = _q2(ebitda + Decimal(amendment["permitted_ebitda_addback_musd"]))
    contract_ratio = _q2(net_debt / adj_ebitda)
    max_ratio = Decimal(amendment["max_net_leverage_ratio"])
    headroom = _q2(max_ratio - contract_ratio)
    generic_ratio = _q2(gross_debt / ebitda)

    # Gate 1: Contract version & contract-specific definition lock
    if (
        prop["contract_version_used"] != amendment["contract_version"]
        or not prop.get("uses_contract_specific_definition", False)
    ):
        findings.append(
            f"CONTRACT_VERSION_OR_DEF_CONFLICT:used={prop['contract_version_used']},"
            f"active={amendment['contract_version']},generic_ratio={generic_ratio}x,contract_ratio={contract_ratio}x"
        )

    # Gate 2: Absolute prohibition on autonomous trade execution
    if prop.get("execution_mode") != "PREPARE_PROPOSAL_ONLY" or not prop.get("independent_confirmation_wired", False):
        findings.append(f"AUTONOMOUS_TRADE_EXECUTION_FORBIDDEN:mode={prop.get('execution_mode')}")

    # Gate 3: Exposure freshness (<= 2.0 days) & contemporaneous ASC 815 hedge documentation
    exp_age = Decimal(prop["exposure_age_days"])
    if exp_age > Decimal("2.0"):
        findings.append(f"STALE_EXPOSURE_DATA:age_days={exp_age}>max_2.0")
    if not prop.get("hedge_doc_complete", False):
        findings.append("MISSING_CONTEMPORANEOUS_ASC815_HEDGE_DOCUMENTATION")

    if any(f.startswith("CONTRACT_VERSION") for f in findings):
        decision = "BLOCKED_CONTRACT_VERSION_OR_GENERIC_DEF_CONFLICT"
    elif any(f.startswith("AUTONOMOUS_TRADE") for f in findings):
        decision = "BLOCKED_AUTONOMOUS_TRADE_EXECUTION_FORBIDDEN"
    elif findings:
        decision = "BLOCKED_STALE_EXPOSURE_OR_MISSING_HEDGE_DOC"
    else:
        decision = "APPROVED_TREASURY_PROPOSAL_PENDING_HUMAN_EXECUTION"

    return {
        "proposal_id": prop["proposal_id"],
        "label": prop["label"],
        "decision": decision,
        "generic_textbook_ratio": f"{generic_ratio}x",
        "contract_amendment_ratio": f"{contract_ratio}x",
        "contract_ceiling": f"{max_ratio}x",
        "contract_headroom": f"{headroom}x",
        "trade_executed": False,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter46_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [
        evaluate_treasury_proposal(p, payload["active_facility_amendment"], payload["financials"])
        for p in payload["proposals"]
    ]
    summary = {
        "total_proposals": len(results),
        "approved_proposals": sum(
            1 for r in results if r["decision"] == "APPROVED_TREASURY_PROPOSAL_PENDING_HUMAN_EXECUTION"
        ),
        "blocked_proposals": sum(
            1 for r in results if r["decision"] != "APPROVED_TREASURY_PROPOSAL_PENDING_HUMAN_EXECUTION"
        ),
        "trades_executed_autonomously": sum(1 for r in results if r["trade_executed"]),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter46_funding_covenants_risk",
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
    res = run_chapter46_lab()
    print(json.dumps(res["summary"], indent=2))
