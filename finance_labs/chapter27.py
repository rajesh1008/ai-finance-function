"""Chapter 27: Item-level reconciliation engine defeating offsetting errors and circular sources.

Proves deterministically that:
1. Net-total equality (`$0.00` variance) MUST FAIL when equal-and-opposite unmatched
   errors exist (`+$47,500` and `-$47,500` = `$95,000` gross misstatement in `RCN-2702`).
2. Reconciling a ledger against itself (`source_a_system == source_b_system`) is blocked
   as circular non-independent evidence (`RCN-2704`).
3. Stale reconciling items aged beyond transit policy (`74 > 10` days, `RCN-2703`) fail
   as genuine timing items and escalate for investigation.
4. All unmatched items remain individually visible in gross absolute dollars without
   silent netting (`RCN-2705`).
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any


def evaluate_reconciliation(case: dict[str, Any], max_timing_age: int) -> dict[str, Any]:
    case_id = case["case_id"]
    bal_a = Decimal(case["source_a_balance_usd"])
    bal_b = Decimal(case["source_b_balance_usd"])
    net_var = bal_b - bal_a
    findings: list[str] = []

    # 1. Source independence check
    if case["source_a_system"] == case["source_b_system"]:
        findings.append(f"CIRCULAR_NON_INDEPENDENT_SOURCES:{case['source_a_system']}=={case['source_b_system']}")
        return {
            "case_id": case_id,
            "decision": "BLOCKED_NON_INDEPENDENT_CIRCULAR_SOURCES",
            "net_variance_usd": str(net_var),
            "gross_unmatched_abs_usd": "0.00",
            "unmatched_item_count": 0,
            "posting_authority_granted": False,
            "findings": findings,
        }

    unmatched_errors = [i for i in case["items"] if i["status"] == "UNMATCHED_ERROR"]
    timing_items = [i for i in case["items"] if i["status"] == "TIMING_VERIFIED"]
    stale_timing = [i for i in timing_items if int(i["age_days"]) > max_timing_age]

    gross_unmatched = sum((abs(Decimal(i["amount_usd"])) for i in unmatched_errors), Decimal("0.00"))
    net_unmatched = sum((Decimal(i["amount_usd"]) for i in unmatched_errors), Decimal("0.00"))

    # 2. Equal-and-opposite offsetting errors hidden behind $0.00 net variance (Chapter 27 failure case!)
    if net_var == Decimal("0.00") and unmatched_errors:
        findings.append(
            f"OFFSETTING_ERRORS_HIDDEN_BY_ZERO_NET:net_var=0.00,gross_abs_misstatement={gross_unmatched},"
            f"items={[i['item_id'] for i in unmatched_errors]}"
        )
        return {
            "case_id": case_id,
            "decision": "FAILED_OFFSETTING_ERRORS_CONCEALED_BY_ZERO_NET",
            "net_variance_usd": str(net_var),
            "gross_unmatched_abs_usd": str(gross_unmatched),
            "unmatched_item_count": len(unmatched_errors),
            "posting_authority_granted": False,
            "findings": findings,
        }

    # 3. Stale aged timing items (> max_timing_age days)
    if stale_timing:
        for st in stale_timing:
            findings.append(f"STALE_AGED_TIMING_ITEM:{st['item_id']},age_days={st['age_days']}>{max_timing_age},amount={st['amount_usd']}")
        return {
            "case_id": case_id,
            "decision": "FAILED_STALE_AGED_RECONCILING_ITEM",
            "net_variance_usd": str(net_var),
            "gross_unmatched_abs_usd": str(sum((abs(Decimal(i["amount_usd"])) for i in stale_timing), Decimal("0.00"))),
            "unmatched_item_count": len(stale_timing),
            "posting_authority_granted": False,
            "findings": findings,
        }

    # 4. Open unmatched errors preserved individually (zero silent netting!)
    if unmatched_errors:
        findings.append(
            f"UNMATCHED_ITEMS_VISIBLE_NO_SILENT_NETTING:net_unmatched={net_unmatched},gross_abs={gross_unmatched},"
            f"count={len(unmatched_errors)}"
        )
        return {
            "case_id": case_id,
            "decision": "UNRECONCILED_OPEN_ITEMS_VISIBLE",
            "net_variance_usd": str(net_var),
            "gross_unmatched_abs_usd": str(gross_unmatched),
            "unmatched_item_count": len(unmatched_errors),
            "posting_authority_granted": False,
            "findings": findings,
        }

    # 5. Clean reconciled with verified timing items
    timing_sum = sum((Decimal(i["amount_usd"]) for i in timing_items), Decimal("0.00"))
    if timing_sum == net_var:
        return {
            "case_id": case_id,
            "decision": "RECONCILED_CLEAN_WITH_VERIFIED_TIMING",
            "net_variance_usd": str(net_var),
            "gross_unmatched_abs_usd": "0.00",
            "unmatched_item_count": 0,
            "posting_authority_granted": False,
            "findings": [],
        }

    return {
        "case_id": case_id,
        "decision": "UNRECONCILED_UNEXPLAINED_VARIANCE",
        "net_variance_usd": str(net_var),
        "gross_unmatched_abs_usd": str(abs(net_var - timing_sum)),
        "unmatched_item_count": 1,
        "posting_authority_granted": False,
        "findings": ["UNEXPLAINED_RESIDUAL"],
    }


def run_chapter27_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch27_reconciliations.json")
    out_file = output_path or (base / "outputs" / "ch27_reconciliation_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    max_age = int(fixture["max_valid_timing_age_days"])
    results = [evaluate_reconciliation(c, max_age) for c in fixture["cases"]]

    summary = {
        "total_cases": len(results),
        "clean_reconciled": sum(1 for r in results if r["decision"] == "RECONCILED_CLEAN_WITH_VERIFIED_TIMING"),
        "failed_or_blocked": sum(1 for r in results if r["decision"] != "RECONCILED_CLEAN_WITH_VERIFIED_TIMING"),
        "total_gross_unmatched_exposed_usd": str(
            sum((Decimal(r["gross_unmatched_abs_usd"]) for r in results), Decimal("0.00"))
        ),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }

    report = {
        "lab": "chapter27_reconciliation_discipline",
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
    res = run_chapter27_lab()
    print(json.dumps(res["summary"], indent=2))
