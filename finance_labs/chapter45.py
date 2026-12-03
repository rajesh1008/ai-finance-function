"""Chapter 45 companion lab: Cash visibility, bank-feed freshness, restricted cash, and liquidity reconciliation."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch45_cash_visibility.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch45_cash_visibility_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_cash_snapshot(snap: dict[str, Any], max_age_hours: Decimal) -> dict[str, Any]:
    """Enforce bank-feed freshness, restricted-cash segregation, and exact Decimal forecast reconciliation."""
    findings: list[str] = []
    unrestricted = Decimal("0.00")
    restricted = Decimal("0.00")
    stale_accounts: list[str] = []

    for acct in snap["accounts"]:
        bal = Decimal(acct["balance_musd"])
        age = Decimal(acct["feed_age_hours"])
        if acct.get("restricted", False):
            restricted += bal
        else:
            unrestricted += bal
        if age > max_age_hours:
            stale_accounts.append(f"{acct['acct']}({age}h)")
            findings.append(f"STALE_BANK_FEED:{acct['acct']}:age={age}h>sla={max_age_hours}h")

    unrestricted = _q2(unrestricted)
    restricted = _q2(restricted)
    claimed_avail = _q2(Decimal(snap["claimed_available_cash_musd"]))

    # Gate 1: Restricted cash commingling check
    commingled = False
    if claimed_avail != unrestricted:
        commingled = True
        overstatement = _q2(claimed_avail - unrestricted)
        findings.append(
            f"RESTRICTED_CASH_COMMINGLED:claimed={claimed_avail},true_unrestricted={unrestricted},"
            f"restricted_pool={restricted},overstatement_musd={overstatement}"
        )

    # Gate 2: Exact Decimal forecast roll-forward check
    inflows = Decimal(snap["forecast_inflows_musd"])
    outflows = Decimal(snap["forecast_outflows_musd"])
    true_ending = _q2(unrestricted + inflows - outflows)
    claimed_ending = _q2(Decimal(snap["claimed_ending_unrestricted_musd"]))
    forecast_gap = _q2(claimed_ending - true_ending)
    if forecast_gap != Decimal("0.00") and not commingled:
        findings.append(
            f"UNRECONCILED_CASH_FORECAST:claimed_end={claimed_ending},true_end={true_ending},gap_musd={forecast_gap}"
        )

    funding_needed = _q2(max(Decimal("0.00"), -true_ending))

    if commingled:
        decision = "BLOCKED_RESTRICTED_CASH_COMMINGLED"
    elif stale_accounts:
        decision = "BLOCKED_STALE_BANK_FEED_ESCALATED"
    elif forecast_gap != Decimal("0.00"):
        decision = "BLOCKED_UNRECONCILED_CASH_FORECAST"
    else:
        decision = "APPROVED_QUALIFIED_LIQUIDITY_BRIEF"

    return {
        "snapshot_id": snap["snapshot_id"],
        "label": snap["label"],
        "decision": decision,
        "true_unrestricted_cash_musd": str(unrestricted),
        "restricted_cash_musd": str(restricted),
        "true_ending_unrestricted_musd": str(true_ending),
        "funding_draw_needed_musd": str(funding_needed),
        "stale_accounts": stale_accounts,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter45_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    max_age = Decimal(payload["max_feed_age_hours"])
    results = [evaluate_cash_snapshot(s, max_age) for s in payload["snapshots"]]
    summary = {
        "total_snapshots": len(results),
        "approved_briefs": sum(1 for r in results if r["decision"] == "APPROVED_QUALIFIED_LIQUIDITY_BRIEF"),
        "blocked_snapshots": sum(1 for r in results if r["decision"] != "APPROVED_QUALIFIED_LIQUIDITY_BRIEF"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter45_cash_visibility_liquidity",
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
    res = run_chapter45_lab()
    print(json.dumps(res["summary"], indent=2))
