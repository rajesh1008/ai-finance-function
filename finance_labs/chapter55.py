"""Chapter 55 companion lab: Binomial uncertainty bounds, pass@k vs pass^k consistency, and release gates."""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch55_reliability_uncertainty.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch55_reliability_uncertainty_results.json"


def _q4(val: float) -> str:
    return str(Decimal(str(val)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def _q2_pct(val: float) -> str:
    return str(Decimal(str(val * 100.0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def evaluate_release_evidence(
    pkg: dict[str, Any],
    monthly_vol: int,
    max_upper: float,
    min_pass_pow3: float,
) -> dict[str, Any]:
    """Compute exact 95% zero-failure binomial upper bound, pass@k vs pass^k, and severity-1 release veto."""
    findings: list[str] = []
    n = int(pkg["sample_n"])
    sev1 = int(pkg["observed_sev1_escapes"])
    p = float(pkg["single_trial_success_prob"])
    k = int(pkg["k_trials"])

    # Exact one-sided 95% Clopper-Pearson upper bound when sev1 == 0: 1 - 0.05^(1/n)
    # When sev1 > 0, conservative upper bound using observed rate + 1.96*se
    if sev1 == 0:
        upper_95 = 1.0 - math.pow(0.05, 1.0 / n)
    else:
        p_hat = sev1 / n
        upper_95 = min(1.0, p_hat + 1.96 * math.sqrt(p_hat * (1.0 - p_hat) / n))

    max_monthly_implied_errors = int(round(upper_95 * monthly_vol))
    pass_at_k = 1.0 - math.pow(1.0 - p, k)
    pass_pow_k = math.pow(p, k)

    if pkg.get("claims_zero_risk", False):
        findings.append(
            f"ZERO_RISK_FALLACY:n={n},95pct_upper_bound={_q2_pct(upper_95)}%,implied_monthly_errors={max_monthly_implied_errors}"
        )
    if sev1 > 0:
        findings.append(f"SEVERITY_1_ESCAPE_VETO:observed_sev1={sev1}")
    if upper_95 > max_upper:
        findings.append(f"SAMPLE_TOO_SMALL_FOR_SCALE:upper_95={_q4(upper_95)}>max={max_upper}")
    if pkg.get("reported_metric") == "pass_at_k" or pass_pow_k < min_pass_pow3:
        findings.append(
            f"PASS_AT_K_MASKING_UNRELIABILITY:pass_at_{k}={_q2_pct(pass_at_k)}%,pass_pow_{k}={_q2_pct(pass_pow_k)}%"
        )

    if sev1 > 0:
        decision = "BLOCKED_SEVERITY_1_ESCAPE_OVERRIDES_AGGREGATE"
    elif pkg.get("claims_zero_risk", False) or upper_95 > max_upper:
        decision = "BLOCKED_INSUFFICIENT_SAMPLE_OR_ZERO_RISK_CLAIM"
    elif pass_pow_k < min_pass_pow3 or pkg.get("reported_metric") == "pass_at_k":
        decision = "BLOCKED_LOW_REPEATED_TRIAL_RELIABILITY"
    else:
        decision = "ELIGIBLE_FOR_LIMITED_SHADOW_ROLLOUT"

    return {
        "pkg_id": pkg["pkg_id"],
        "label": pkg["label"],
        "decision": decision,
        "sample_n": n,
        "observed_sev1_escapes": sev1,
        "upper_95pct_failure_bound_pct": _q2_pct(upper_95),
        "implied_max_monthly_errors_at_41k": max_monthly_implied_errors,
        "pass_at_3_pct": _q2_pct(pass_at_k),
        "pass_pow_3_pct": _q2_pct(pass_pow_k),
        "evidence_tier": pkg["evidence_tier"],
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter55_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [
        evaluate_release_evidence(
            p,
            int(payload["monthly_invoice_volume"]),
            float(payload["max_allowed_95pct_upper_bound"]),
            float(payload["min_pass_pow3_reliability"]),
        )
        for p in payload["packages"]
    ]
    summary = {
        "total_packages": len(results),
        "eligible_for_shadow": sum(1 for r in results if r["decision"] == "ELIGIBLE_FOR_LIMITED_SHADOW_ROLLOUT"),
        "blocked_packages": sum(1 for r in results if r["decision"] != "ELIGIBLE_FOR_LIMITED_SHADOW_ROLLOUT"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter55_reliability_uncertainty_bounds",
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
    res = run_chapter55_lab()
    print(json.dumps(res["summary"], indent=2))
