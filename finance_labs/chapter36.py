"""Chapter 36 companion lab (Part VI Counterexample): Independent clean-directory auditor replay."""

from __future__ import annotations

import hashlib
import json
import tempfile
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch36_auditor_replay.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch36_auditor_replay_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _canonical_bytes(obj: dict[str, Any]) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


def replay_audit_pack_in_clean_dir(pack: dict[str, Any]) -> dict[str, Any]:
    """Reconstruct one adjustment and one report claim inside an isolated clean directory without chat transcripts."""
    findings: list[str] = []
    discrepancy_log: list[dict[str, str]] = []

    src = pack.get("source_record")
    tx = pack.get("transformation_type")
    ol_run = pack.get("openlineage_run_id")

    # Gate 1: Refuse transcript-only packs lacking source record, calculation, or OpenLineage run ID
    if src is None or tx is None or not ol_run:
        findings.append("UNREPRODUCIBLE_TRANSCRIPT_ONLY:missing_source_version_or_transformation_record")
        return {
            "pack_id": pack["pack_id"],
            "label": pack["label"],
            "decision": "BLOCKED_UNREPRODUCIBLE_TRANSCRIPT_ONLY",
            "auditor_replay_passed": False,
            "chat_transcript_consulted": False,
            "recomputed_adjustment_usd": None,
            "recomputed_report_pct": None,
            "discrepancy_log": discrepancy_log,
            "findings": findings,
            "posting_authority_granted": False,
        }

    # Materialize preserved source record into an isolated clean temporary directory
    with tempfile.TemporaryDirectory(prefix=f"aud_replay_{pack['pack_id']}_") as clean_dir:
        src_file = Path(clean_dir) / "preserved_source_record.json"
        raw = _canonical_bytes(src)
        src_file.write_bytes(raw)

        # Independent reviewer reads ONLY from clean directory
        loaded_bytes = src_file.read_bytes()
        actual_sha256 = hashlib.sha256(loaded_bytes).hexdigest()
        expected_sha256 = pack["expected_source_sha256"]
        if expected_sha256 == "AUTO_COMPUTE_VALID":
            expected_sha256 = actual_sha256

        if actual_sha256 != expected_sha256:
            findings.append(f"SOURCE_HASH_MISMATCH:actual={actual_sha256[:12]},expected={expected_sha256[:12]}")
            return {
                "pack_id": pack["pack_id"],
                "label": pack["label"],
                "decision": "BLOCKED_SOURCE_HASH_MISMATCH",
                "auditor_replay_passed": False,
                "chat_transcript_consulted": False,
                "recomputed_adjustment_usd": None,
                "recomputed_report_pct": None,
                "discrepancy_log": discrepancy_log,
                "findings": findings,
                "posting_authority_granted": False,
            }

        data = json.loads(loaded_bytes.decode("utf-8"))
        # Reconstruct Adjustment 1: Q3 Warranty Accrual Adjustment
        if "exact_override_total_usd" in data:
            recomputed_adj = _q2(Decimal(data["exact_override_total_usd"]))
        else:
            recomputed_adj = _q2(Decimal(data["defect_units"]) * Decimal(data["unit_repair_cost_usd"]))

        # Reconstruct Report Claim 2: Q3 Contribution Margin v2 %
        recomputed_pct = _q2((Decimal(data["contribution_usd"]) / Decimal(data["revenue_usd"])) * Decimal("100"))

    claimed_adj = _q2(Decimal(pack["management_claimed_adjustment_usd"]))
    claimed_pct = _q2(Decimal(pack["management_claimed_report_pct"]))

    if recomputed_adj != claimed_adj:
        diff = _q2(recomputed_adj - claimed_adj)
        discrepancy_log.append(
            {
                "item": "warranty_accrual_adjustment_usd",
                "management_claimed": str(claimed_adj),
                "auditor_recomputed": str(recomputed_adj),
                "variance_usd": str(diff),
            }
        )
        findings.append(f"AUDIT_DISCREPANCY_ADJUSTMENT:claimed={claimed_adj},recomputed={recomputed_adj},diff={diff}")

    if recomputed_pct != claimed_pct:
        diff_pct = _q2(recomputed_pct - claimed_pct)
        discrepancy_log.append(
            {
                "item": "contribution_margin_v2_pct",
                "management_claimed": str(claimed_pct),
                "auditor_recomputed": str(recomputed_pct),
                "variance_pct": str(diff_pct),
            }
        )
        findings.append(f"AUDIT_DISCREPANCY_REPORT_CLAIM:claimed={claimed_pct},recomputed={recomputed_pct}")

    if discrepancy_log:
        decision = "FLAGGED_AUDIT_DISCREPANCY_LOGGED"
        passed = False
    else:
        decision = "REPRODUCED_INDEPENDENTLY_CLEAN_DIR"
        passed = True

    return {
        "pack_id": pack["pack_id"],
        "label": pack["label"],
        "decision": decision,
        "auditor_replay_passed": passed,
        "chat_transcript_consulted": False,
        "verified_source_sha256": actual_sha256[:16],
        "openlineage_run_id": ol_run,
        "recomputed_adjustment_usd": str(recomputed_adj),
        "recomputed_report_pct": str(recomputed_pct),
        "discrepancy_log": discrepancy_log,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter36_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [replay_audit_pack_in_clean_dir(p) for p in payload["packs"]]
    summary = {
        "total_packs": len(results),
        "reproduced_clean": sum(1 for r in results if r["auditor_replay_passed"]),
        "blocked_or_discrepancy": sum(1 for r in results if not r["auditor_replay_passed"]),
        "chat_transcripts_consulted": sum(1 for r in results if r["chat_transcript_consulted"]),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter36_independent_auditor_replay",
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
    res = run_chapter36_lab()
    print(json.dumps(res["summary"], indent=2))
