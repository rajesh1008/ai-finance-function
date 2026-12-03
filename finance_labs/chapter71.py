"""Chapter 71 companion lab: Scaling across 64 entities with ownership, tests, and queue capacity intact."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any


def evaluate_expansion_wave(wave: dict[str, Any], max_util: Decimal) -> dict[str, Any]:
    """Gate multi-entity rollout on 100% entity test coverage, ERP coverage, review headroom, and ownership."""
    target_n = int(wave["target_entities_count"])
    tested_n = int(wave["entities_with_representative_tests"])
    req_erps = set(wave["required_erp_adapters"])
    ver_erps = set(wave["erp_adapters_verified"])
    missing_erps = sorted(req_erps - ver_erps)

    exceptions = Decimal(wave["projected_monthly_exceptions"])
    cap = Decimal(wave["monthly_reviewer_capacity"])
    util_pct = ((exceptions * Decimal("100")) / cap).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    findings: list[str] = []
    if tested_n < target_n:
        findings.append(f"UNTESTED_ENTITIES_IN_ROLLOUT:{tested_n}/{target_n}_tested")
    if missing_erps:
        findings.append(f"UNVERIFIED_ERP_ADAPTERS:{','.join(missing_erps)}")
    if util_pct > max_util:
        findings.append(f"REVIEW_QUEUE_CAPACITY_OVERLOAD:{util_pct}%>{max_util}%")
    if not wave.get("service_owner_assigned") or not wave.get("gbs_tower_owner_assigned"):
        findings.append("MISSING_SERVICE_OR_GBS_TOWER_OWNER")

    if tested_n < target_n or missing_erps:
        decision = "BLOCKED_PREMATURE_UNTESTED_ENTITY_ROLLOUT"
    elif util_pct > max_util:
        decision = "BLOCKED_REVIEW_CAPACITY_OVERLOAD"
    elif findings:
        decision = "BLOCKED_MISSING_SERVICE_OWNERSHIP"
    else:
        decision = "APPROVED_BOUNDED_EXPANSION_WAVE"

    return {
        "wave_id": wave["wave_id"],
        "label": wave["label"],
        "target_entities_count": target_n,
        "entities_with_representative_tests": tested_n,
        "review_queue_utilization_pct": str(util_pct),
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter71_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))
    max_util = Decimal(str(payload["max_review_queue_utilization_pct"]))

    results = [evaluate_expansion_wave(w, max_util) for w in payload["waves"]]
    approved = sum(1 for r in results if r["decision"] == "APPROVED_BOUNDED_EXPANSION_WAVE")

    report = {
        "lab": "chapter71_scaling_with_ownership",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": results,
        "summary": {
            "total_waves": len(results),
            "approved_waves": approved,
            "blocked_waves": len(results) - approved,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter71_lab(
        base / "data/ch71_scaling_ownership.json",
        base / "outputs/ch71_scaling_ownership_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
