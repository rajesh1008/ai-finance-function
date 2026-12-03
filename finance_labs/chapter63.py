"""Chapter 63 companion lab: Control assurance testing—design vs. operating effectiveness."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

MIN_RETEST_SAMPLE = 10


def _deterministic_sample_indices(pop_size: int, sample_size: int) -> list[int]:
    """Transparent systematic sampling across 1..pop_size without hidden random seeds."""
    if sample_size <= 0 or pop_size <= 0:
        return []
    step = Decimal(pop_size) / Decimal(sample_size)
    return [int((Decimal(i) * step).to_integral_value(rounding=ROUND_HALF_UP)) + 1 for i in range(sample_size)]


def evaluate_control_assurance(ctl: dict[str, Any]) -> dict[str, Any]:
    """Evaluate design effectiveness, sampled operating effectiveness, and remediation proof."""
    pop_n = int(ctl["population_size"])
    samp_n = int(ctl["sample_size"])
    exc_n = int(ctl["operating_exceptions"])
    retest_n = int(ctl["retest_sample_size"])
    exc_rate = (
        (Decimal(exc_n) * Decimal("100") / Decimal(samp_n)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if samp_n > 0
        else Decimal("0.00")
    )

    findings: list[str] = []
    if not ctl.get("design_effective"):
        findings.append("CONTROL_DESIGN_DEFICIENCY_SOD_OR_SCOPE_GAP")
    if exc_n > 0:
        findings.append(f"OPERATING_EFFECTIVENESS_EXCEPTIONS:{exc_n}/{samp_n}({exc_rate}%)")
    if ctl.get("prior_deficiency_open") and retest_n < MIN_RETEST_SAMPLE:
        findings.append(f"UNVERIFIED_REMEDIATION_RETEST:retest_n={retest_n}<min_{MIN_RETEST_SAMPLE}")
    if Decimal(str(ctl["evidence_complete_pct"])) < Decimal("100.00"):
        findings.append(f"INCOMPLETE_AUDIT_EVIDENCE:{ctl['evidence_complete_pct']}%")

    if not ctl.get("design_effective"):
        decision = "DESIGN_DEFICIENCY_BLOCK_RELIANCE"
    elif exc_n > 0:
        decision = "OPERATING_DEFICIENCY_REMEDIATION_REQUIRED"
    elif ctl.get("prior_deficiency_open") and retest_n < MIN_RETEST_SAMPLE:
        decision = "REMEDIATION_UNVERIFIED_KEEP_OPEN"
    else:
        decision = "EFFECTIVE_DESIGN_AND_OPERATION"

    return {
        "control_id": ctl["control_id"],
        "label": ctl["label"],
        "policy_signed": bool(ctl["policy_signed"]),
        "design_effective": bool(ctl["design_effective"]),
        "population_size": pop_n,
        "sample_size": samp_n,
        "sample_indices_preview": _deterministic_sample_indices(pop_n, samp_n)[:5],
        "operating_exceptions": exc_n,
        "exception_rate_pct": str(exc_rate),
        "retest_sample_size": retest_n,
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter63_lab(data_path: Path, output_path: Path | None = None) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    fixture_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    payload = json.loads(raw_bytes.decode("utf-8"))

    results = [evaluate_control_assurance(c) for c in payload["controls"]]
    effective = sum(1 for r in results if r["decision"] == "EFFECTIVE_DESIGN_AND_OPERATION")

    report = {
        "lab": "chapter63_control_assurance_testing",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": fixture_sha256,
        "results": results,
        "summary": {
            "total_controls_tested": len(results),
            "effective_controls": effective,
            "deficient_or_open_controls": len(results) - effective,
            "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
        },
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    res = run_chapter63_lab(
        base / "data/ch63_control_assurance.json",
        base / "outputs/ch63_control_assurance_results.json",
    )
    print(json.dumps(res["summary"], indent=2))
