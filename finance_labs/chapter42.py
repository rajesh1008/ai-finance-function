"""Chapter 42 companion lab (Part VII Counterexample): Exact PVM bridge & operational evidence verifier."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch42_pvm_variance.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch42_pvm_variance_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_exact_decompositions(lines: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute exact observed variance and both Convention A and Convention B PVM decompositions."""
    tot_b_qty = sum((Decimal(x["budget_qty"]) for x in lines), Decimal("0"))
    tot_a_qty = sum((Decimal(x["actual_qty"]) for x in lines), Decimal("0"))
    tot_b_gm = _q2(sum((Decimal(x["budget_qty"]) * Decimal(x["budget_gm_per_unit"]) for x in lines), Decimal("0")))
    tot_a_gm = _q2(sum((Decimal(x["actual_qty"]) * Decimal(x["actual_gm_per_unit"]) for x in lines), Decimal("0")))
    observed_var = _q2(tot_a_gm - tot_b_gm)
    budget_avg_gm = tot_b_gm / tot_b_qty

    volume_eff = _q2((tot_a_qty - tot_b_qty) * budget_avg_gm)
    mix_eff = Decimal("0")
    rate_at_actual = Decimal("0")
    rate_at_budget = Decimal("0")
    interaction = Decimal("0")

    for x in lines:
        bq = Decimal(x["budget_qty"])
        aq = Decimal(x["actual_qty"])
        bgm = Decimal(x["budget_gm_per_unit"])
        agm = Decimal(x["actual_gm_per_unit"])
        expected_at_budget_mix = tot_a_qty * (bq / tot_b_qty)
        mix_eff += (aq - expected_at_budget_mix) * bgm
        rate_at_actual += aq * (agm - bgm)
        rate_at_budget += bq * (agm - bgm)
        interaction += (aq - bq) * (agm - bgm)

    return {
        "budget_total_gm_usd": str(tot_b_gm),
        "actual_total_gm_usd": str(tot_a_gm),
        "observed_total_variance_usd": str(observed_var),
        "convention_a": {
            "volume_usd": str(_q2(volume_eff)),
            "mix_usd": str(_q2(mix_eff)),
            "rate_at_actual_qty_usd": str(_q2(rate_at_actual)),
            "interaction_usd": "0.00",
            "sum_usd": str(_q2(volume_eff + mix_eff + rate_at_actual)),
        },
        "convention_b": {
            "volume_usd": str(_q2(volume_eff)),
            "mix_usd": str(_q2(mix_eff)),
            "pure_rate_at_budget_qty_usd": str(_q2(rate_at_budget)),
            "explicit_interaction_usd": str(_q2(interaction)),
            "sum_usd": str(_q2(volume_eff + mix_eff + rate_at_budget + interaction)),
        },
    }


def audit_bridge_candidate(
    bridge: dict[str, Any],
    exact: dict[str, Any],
    evidence_store: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Validate exact reconciliation to observed variance, convention disclosure, and operational evidence."""
    findings: list[str] = []
    observed = Decimal(exact["observed_total_variance_usd"])
    claimed_sum = _q2(
        Decimal(bridge["claimed_volume_usd"])
        + Decimal(bridge["claimed_mix_usd"])
        + Decimal(bridge["claimed_rate_usd"])
        + Decimal(bridge["claimed_interaction_usd"])
    )
    bridge_error = _q2(claimed_sum - observed)
    if bridge_error != Decimal("0.00"):
        findings.append(f"BRIDGE_RECONCILIATION_ERROR:claimed_sum={claimed_sum},observed={observed},gap={bridge_error}")

    if not bridge.get("convention_disclosed", False):
        findings.append(f"UNDISCLOSED_INTERACTION_CONVENTION:{bridge['convention']}")

    ev = evidence_store.get(bridge.get("cited_evidence_id", ""))
    contradicted = False
    if ev is None:
        findings.append("MISSING_PRODUCTION_EVIDENCE_LINK")
    else:
        if bridge["claimed_cause"] in ev.get("contradicted_causes", []):
            contradicted = True
            findings.append(
                f"CAUSE_CONTRADICTED_BY_PRODUCTION_LOG:claimed={bridge['claimed_cause']},verified={ev['verified_cause']}"
            )
        elif bridge["claimed_cause"] != ev.get("verified_cause"):
            findings.append(f"UNVERIFIED_CAUSAL_HYPOTHESIS:{bridge['claimed_cause']}")

    if bridge_error != Decimal("0.00") or contradicted:
        decision = "BLOCKED_UNRECONCILED_AND_CONTRADICTED_BRIDGE"
    elif not bridge.get("convention_disclosed", False):
        decision = "BLOCKED_UNDISCLOSED_INTERACTION_CONVENTION"
    elif findings:
        decision = "BLOCKED_EVIDENCE_GAP"
    else:
        decision = "APPROVED_RECONCILED_EVIDENCE_BRIDGE"

    return {
        "bridge_id": bridge["bridge_id"],
        "label": bridge["label"],
        "convention": bridge["convention"],
        "claimed_sum_usd": str(claimed_sum),
        "observed_variance_usd": str(observed),
        "bridge_error_usd": str(bridge_error),
        "decision": decision,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter42_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    exact = compute_exact_decompositions(payload["lines"])
    results = [audit_bridge_candidate(b, exact, payload["production_evidence"]) for b in payload["bridges"]]
    summary = {
        "total_bridges": len(results),
        "approved_reconciled": sum(1 for r in results if r["decision"] == "APPROVED_RECONCILED_EVIDENCE_BRIDGE"),
        "blocked_bridges": sum(1 for r in results if r["decision"] != "APPROVED_RECONCILED_EVIDENCE_BRIDGE"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter42_pvm_variance_bridge",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "exact_decompositions": exact,
        "results": results,
        "summary": summary,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter42_lab()
    print(json.dumps({"exact": res["exact_decompositions"], "summary": res["summary"]}, indent=2))
