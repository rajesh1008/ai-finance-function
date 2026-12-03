"""Chapter 29: Intercompany counterparty matrix and elimination-readiness engine.

Reconciles reciprocal intercompany pairs by `(seller_entity, buyer_entity, period, currency)`
before consolidation, prohibiting silent group-level plugs on unilateral entries (`IC-2902`),
isolating period/currency cut-off mismatches (`IC-2903`), FX rate gaps (`IC-2904`), and
transfer-pricing markup disputes (`IC-2905`) requiring local-entity and tax acceptance.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any


def reconcile_ic_pair(case: dict[str, Any]) -> dict[str, Any]:
    ar = Decimal(case["seller_ar_usd"])
    ap = Decimal(case["buyer_ap_usd"])
    diff = ar - ap
    findings: list[str] = []

    # 1. Unilateral / missing reciprocal counterparty entry (Chapter 29 failure case!)
    if ap == Decimal("0.00") and ar > Decimal("0.00"):
        findings.append(f"UNILATERAL_IC_BALANCE:seller_ar={ar},buyer_ap=0.00,group_plug_prohibited=True")
        return {
            "case_id": case["case_id"],
            "pair": f"{case['seller_entity']}->{case['buyer_entity']}",
            "decision": "BLOCKED_NO_RECIPROCAL_ENTRY_NO_GROUP_PLUG",
            "elimination_proposed_usd": "0.00",
            "unmatched_exposure_usd": str(abs(diff)),
            "group_plug_used_usd": "0.00",
            "local_acceptance_required": True,
            "posting_authority_granted": False,
            "findings": findings,
        }

    # 2. Cross-period and/or cross-currency mismatch
    if case["seller_period"] != case["buyer_period"]:
        findings.append(
            f"IC_PERIOD_MISMATCH:seller={case['seller_period']}!=buyer={case['buyer_period']},"
            f"ccy={case['seller_ccy']}/{case['buyer_ccy']},usd_diff={diff}"
        )
        return {
            "case_id": case["case_id"],
            "pair": f"{case['seller_entity']}->{case['buyer_entity']}",
            "decision": "HOLD_PERIOD_AND_CURRENCY_MISMATCH_LOCAL_ACCEPTANCE_REQUIRED",
            "elimination_proposed_usd": "0.00",
            "unmatched_exposure_usd": str(ar),
            "group_plug_used_usd": "0.00",
            "local_acceptance_required": True,
            "posting_authority_granted": False,
            "findings": findings,
        }

    # 3. Transfer-pricing markup dispute
    if case["difference_cause"] == "TRANSFER_PRICING_MARKUP_DISPUTE" and diff != Decimal("0.00"):
        findings.append(f"TRANSFER_PRICING_MARKUP_GAP:usd_diff={diff},requires_tax_and_local_controller_acceptance")
        return {
            "case_id": case["case_id"],
            "pair": f"{case['seller_entity']}->{case['buyer_entity']}",
            "decision": "HOLD_TRANSFER_PRICING_DISPUTE_TAX_AND_LOCAL_SIGNOFF",
            "elimination_proposed_usd": "0.00",
            "unmatched_exposure_usd": str(abs(diff)),
            "group_plug_used_usd": "0.00",
            "local_acceptance_required": True,
            "posting_authority_granted": False,
            "findings": findings,
        }

    # 4. FX rate translation gap within same period
    if diff != Decimal("0.00") and case["difference_cause"] == "FX_RATE_DIFFERENCE":
        findings.append(f"FX_REMEASUREMENT_VARIANCE:usd_diff={diff},revalue_at_closing_spot_before_elimination")
        return {
            "case_id": case["case_id"],
            "pair": f"{case['seller_entity']}->{case['buyer_entity']}",
            "decision": "HOLD_FX_RATE_DISAGREEMENT_REVALUE_BEFORE_ELIMINATION",
            "elimination_proposed_usd": "0.00",
            "unmatched_exposure_usd": str(abs(diff)),
            "group_plug_used_usd": "0.00",
            "local_acceptance_required": True,
            "posting_authority_granted": False,
            "findings": findings,
        }

    # 5. Clean exact reciprocal match -> elimination proposal ready
    return {
        "case_id": case["case_id"],
        "pair": f"{case['seller_entity']}->{case['buyer_entity']}",
        "decision": "ELIMINATION_PROPOSAL_READY",
        "elimination_proposed_usd": str(ar),
        "unmatched_exposure_usd": "0.00",
        "group_plug_used_usd": "0.00",
        "local_acceptance_required": False,
        "posting_authority_granted": False,
        "findings": [],
    }


def run_chapter29_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch29_intercompany.json")
    out_file = output_path or (base / "outputs" / "ch29_intercompany_results.json")

    raw_bytes = data_file.read_bytes()
    fx = json.loads(raw_bytes.decode("utf-8"))
    results = [reconcile_ic_pair(c) for c in fx["cases"]]

    summary = {
        "total_pairs": len(results),
        "elimination_ready_count": sum(1 for r in results if r["decision"] == "ELIMINATION_PROPOSAL_READY"),
        "held_or_blocked_count": sum(1 for r in results if r["decision"] != "ELIMINATION_PROPOSAL_READY"),
        "total_group_plugs_used_usd": str(sum((Decimal(r["group_plug_used_usd"]) for r in results), Decimal("0.00"))),
        "total_unmatched_ic_exposure_usd": str(
            sum((Decimal(r["unmatched_exposure_usd"]) for r in results), Decimal("0.00"))
        ),
        "posting_authority_granted_count": 0,
    }

    report = {
        "lab": "chapter29_intercompany_before_elimination",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": fx["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "results": results,
        "summary": summary,
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter29_lab()
    print(json.dumps(res["summary"], indent=2))
