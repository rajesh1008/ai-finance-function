"""Chapter 35 companion lab: Controlled board-pack release builder and evidence-freeze gate."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch35_board_pack_release.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch35_board_pack_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def evaluate_board_pack_release(rel: dict[str, Any], sec_net_income: Decimal) -> dict[str, Any]:
    """Enforce frozen-snapshot consistency, owner sign-off, dispute disclosure, and SEC Form 10-Q tie-out."""
    findings: list[str] = []
    frozen_hash = rel["frozen_snapshot_hash"]
    table_rev = _q2(Decimal(rel["table_revenue_musd"]))
    table_ni = _q2(Decimal(rel["table_net_income_musd"]))

    # 1. Table snapshot hash check
    if rel["table_snapshot_hash"] != frozen_hash:
        findings.append(f"TABLE_SNAPSHOT_MISMATCH:{rel['table_snapshot_hash']}!={frozen_hash}")

    # 2. Narrative block snapshot binding, numeric consistency, and owner sign-off
    stale_narrative = False
    unsigned_narrative = False
    for blk in rel.get("narrative_blocks", []):
        if blk["bound_snapshot_hash"] != frozen_hash:
            stale_narrative = True
            drift = _q2(table_rev - Decimal(blk["quoted_revenue_musd"]))
            findings.append(
                f"STALE_POST_SIGNOFF_METRIC_REFRESH:{blk['block_id']}:bound={blk['bound_snapshot_hash']},frozen={frozen_hash},rev_drift_musd={drift}"
            )
        elif _q2(Decimal(blk["quoted_revenue_musd"])) != table_rev:
            stale_narrative = True
            findings.append(f"NARRATIVE_TABLE_VALUE_MISMATCH:{blk['block_id']}")
        if not blk.get("owner_signed", False):
            unsigned_narrative = True
            findings.append(f"UNAPPROVED_NARRATIVE_BLOCK:{blk['block_id']}:owner={blk['owner']}")

    # 3. Active operational disputes at board deadline
    undisclosed_dispute = False
    disclosed_dispute_count = 0
    for disp in rel.get("active_disputes", []):
        if disp.get("explicitly_disclosed_in_pack") and disp.get("cfo_acknowledged"):
            disclosed_dispute_count += 1
        else:
            undisclosed_dispute = True
            findings.append(f"UNDISCLOSED_ACTIVE_DISPUTE:{disp['dispute_id']}")

    # 4. Internal board pack vs draft SEC Form 10-Q US GAAP tie-out (GAP-04)
    sec_gap = _q2(table_ni - sec_net_income)
    if sec_gap != Decimal("0.00"):
        findings.append(f"SEC_10Q_TIEOUT_GAP:board_ni={table_ni},sec_10q_ni={sec_net_income},gap_musd={sec_gap}")

    # 5. CFO sign-off
    if not rel.get("cfo_approved", False):
        findings.append("MISSING_CFO_RELEASE_APPROVAL")

    # 6. Correction notice check if superseding a prior release
    if rel.get("prior_release_id") and not rel.get("correction_notice"):
        findings.append(f"SILENT_SUPERSEDE_WITHOUT_CORRECTION_NOTICE:prior={rel['prior_release_id']}")

    # Deterministic manifest hash over frozen bundle
    manifest_payload = json.dumps(
        {
            "release_id": rel["release_id"],
            "frozen_snapshot_hash": frozen_hash,
            "table_revenue_musd": str(table_rev),
            "table_net_income_musd": str(table_ni),
            "block_ids": [b["block_id"] for b in rel.get("narrative_blocks", [])],
        },
        sort_keys=True,
    ).encode("utf-8")
    manifest_sha256 = hashlib.sha256(manifest_payload).hexdigest()[:16]

    if stale_narrative:
        decision = "BLOCKED_STALE_POST_SIGNOFF_METRIC_REFRESH"
    elif unsigned_narrative:
        decision = "BLOCKED_UNAPPROVED_NARRATIVE_BLOCK"
    elif undisclosed_dispute:
        decision = "BLOCKED_UNDISCLOSED_ACTIVE_DISPUTE"
    elif sec_gap != Decimal("0.00"):
        decision = "BLOCKED_INTERNAL_VS_SEC_FILING_TIEOUT_GAP"
    elif findings:
        decision = "BLOCKED_RELEASE_POLICY_VIOLATION"
    elif disclosed_dispute_count > 0:
        decision = "RELEASED_WITH_EXPLICIT_DISPUTE_DISCLOSURE"
    else:
        decision = "RELEASED_FROZEN_BOARD_PACK"

    return {
        "release_id": rel["release_id"],
        "label": rel["label"],
        "frozen_snapshot_hash": frozen_hash,
        "manifest_sha256": manifest_sha256,
        "decision": decision,
        "disclosed_disputes": disclosed_dispute_count,
        "has_correction_notice": bool(rel.get("correction_notice")),
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter35_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    sec_ni = _q2(Decimal(payload["sec_10q_draft_net_income_musd"]))
    results = [evaluate_board_pack_release(r, sec_ni) for r in payload["releases"]]
    summary = {
        "total_release_candidates": len(results),
        "released_clean_or_provisional": sum(1 for r in results if r["decision"].startswith("RELEASED_")),
        "blocked_releases": sum(1 for r in results if r["decision"].startswith("BLOCKED_")),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter35_controlled_board_pack_release",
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
    res = run_chapter35_lab()
    print(json.dumps(res["summary"], indent=2))
