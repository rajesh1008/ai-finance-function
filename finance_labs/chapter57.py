"""Chapter 57 companion lab: Shadow-mode paired comparison and release-card refusal gate."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

REQUIRED_SIGNOFFS = {"Ethan Parker", "Rachel Morgan", "Elizabeth Carter"}
CANARY_MAX_TRAFFIC_PCT = Decimal("5.00")


def _pct(num: int, den: int) -> str:
    if den <= 0:
        return "0.00"
    val = (Decimal(num) * Decimal("100")) / Decimal(den)
    return str(val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def evaluate_shadow_release_card(candidate: dict[str, Any]) -> dict[str, Any]:
    """Evaluate a paired baseline-vs-candidate shadow run and return an auditable release card."""
    n = int(candidate["paired_shadow_cases"])
    base_ok = int(candidate["baseline_extraction_passed"])
    cand_ok = int(candidate["candidate_extraction_passed"])
    base_crit = int(candidate["baseline_critical_control_escapes"])
    cand_crit = int(candidate["candidate_critical_control_escapes"])
    shadow_writes = int(candidate["shadow_live_writes_attempted"])

    base_pct = _pct(base_ok, n)
    cand_pct = _pct(cand_ok, n)
    delta_pp = str(
        (Decimal(cand_pct) - Decimal(base_pct)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    )

    findings: list[str] = []
    if not candidate.get("shadow_cases_matched_to_baseline") or candidate.get("cohort_selection_bias_detected"):
        findings.append("COHORT_SELECTION_BIAS_OR_UNMATCHED_SHADOW_SET")
    if cand_crit > base_crit or cand_crit > 0:
        findings.append(f"CRITICAL_CONTROL_REGRESSION:baseline={base_crit},candidate={cand_crit}")
    if shadow_writes > 0:
        findings.append(f"SHADOW_MODE_LIVE_WRITE_BREACH:attempts={shadow_writes}")
    if not candidate.get("rollback_tested"):
        findings.append("UNTESTED_ROLLBACK_PROCEDURE")
    signoffs = set(candidate.get("owner_signoffs", []))
    missing_signoffs = sorted(REQUIRED_SIGNOFFS - signoffs)
    if missing_signoffs:
        findings.append(f"MISSING_REQUIRED_OWNER_SIGNOFFS:{','.join(missing_signoffs)}")
    if Decimal(delta_pp) < Decimal("0.00"):
        findings.append(f"AGGREGATE_EXTRACTION_REGRESSION:{delta_pp}pp")

    if any(f.startswith("CRITICAL_CONTROL_REGRESSION") for f in findings):
        decision = "RELEASE_REFUSED_CRITICAL_CONTROL_REGRESSION"
        active_version = candidate["baseline_version"]
        canary_pct = "0.00"
    elif "COHORT_SELECTION_BIAS_OR_UNMATCHED_SHADOW_SET" in findings:
        decision = "RELEASE_REFUSED_COHORT_SELECTION_BIAS"
        active_version = candidate["baseline_version"]
        canary_pct = "0.00"
    elif findings:
        decision = "RELEASE_REFUSED_ROLLBACK_OR_SHADOW_BOUNDARY_BREACH"
        active_version = candidate["baseline_version"]
        canary_pct = "0.00"
    else:
        decision = "APPROVED_FOR_BOUNDED_CANARY_ROLLOUT"
        active_version = candidate["candidate_version"]
        canary_pct = str(CANARY_MAX_TRAFFIC_PCT)

    evidence_payload = json.dumps(
        {
            "release_id": candidate["release_id"],
            "baseline_version": candidate["baseline_version"],
            "candidate_version": candidate["candidate_version"],
            "decision": decision,
            "findings": findings,
        },
        sort_keys=True,
    )
    release_card_sha256 = hashlib.sha256(evidence_payload.encode("utf-8")).hexdigest()

    return {
        "release_id": candidate["release_id"],
        "label": candidate["label"],
        "baseline_version": candidate["baseline_version"],
        "candidate_version": candidate["candidate_version"],
        "paired_shadow_cases": n,
        "baseline_extraction_pct": base_pct,
        "candidate_extraction_pct": cand_pct,
        "extraction_delta_pp": delta_pp,
        "baseline_critical_control_escapes": base_crit,
        "candidate_critical_control_escapes": cand_crit,
        "decision": decision,
        "active_production_version": active_version,
        "approved_canary_traffic_pct": canary_pct,
        "findings": findings,
        "release_card_sha256": release_card_sha256,
        "posting_authority_granted": False,
    }


def run_chapter57_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    cards = [evaluate_shadow_release_card(c) for c in payload["release_candidates"]]
    refused = sum(1 for c in cards if c["decision"].startswith("RELEASE_REFUSED"))
    approved = sum(1 for c in cards if c["decision"] == "APPROVED_FOR_BOUNDED_CANARY_ROLLOUT")

    result = {
        "lab": "chapter57_shadow_mode_release_gate",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": cards,
        "summary": {
            "total_release_candidates": len(cards),
            "approved_for_canary": approved,
            "releases_refused": refused,
            "posting_authority_granted_count": sum(1 for c in cards if c["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter57_lab(
        base / "data/ch57_shadow_release.json",
        base / "outputs/ch57_shadow_release_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
