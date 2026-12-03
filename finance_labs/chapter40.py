"""Chapter 40 companion lab: Executed offline model comparison & forecast model-card governance."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch40_model_selection.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch40_model_selection_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _fit_ols_single_covariate(xs: list[Decimal], ys: list[Decimal]) -> tuple[Decimal, Decimal]:
    """Closed-form exact Decimal OLS y = a + b*x."""
    n = Decimal(len(xs))
    mx = sum(xs, Decimal("0")) / n
    my = sum(ys, Decimal("0")) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) * (x - mx) for x in xs)
    slope = num / den
    intercept = my - slope * mx
    return intercept, slope


def run_executed_offline_benchmark(records: list[dict[str, Any]], train_end: int, season_len: int) -> dict[str, Any]:
    """Execute 3 transparent forecasting models on expanding rolling origins (h=1) over held-out quarters."""
    revs = [Decimal(r["revenue_musd"]) for r in records]
    bklg = [Decimal(r["backlog_musd"]) for r in records]

    snaive_errs: list[Decimal] = []
    ets_errs: list[Decimal] = []
    cov_errs: list[Decimal] = []
    cov_covered_80 = 0

    # Expanding rolling-origin h=1 across held-out indices [train_end .. len-1]
    for i in range(train_end, len(records)):
        actual = revs[i]

        # Model 1: Seasonal Naive y_{t-4}
        p_snaive = revs[i - season_len]
        snaive_errs.append(abs(actual - p_snaive))

        # Model 2: Simple Additive Trend + Seasonal ETS proxy: y_{t-4} + mean YoY step
        yoy_steps = [revs[k] - revs[k - season_len] for k in range(season_len, i)]
        avg_yoy = sum(yoy_steps, Decimal("0")) / Decimal(len(yoy_steps))
        p_ets = revs[i - season_len] + avg_yoy
        ets_errs.append(abs(actual - p_ets))

        # Model 3: Covariate-Informed OLS using signed known-future backlog_musd at origin i
        a, b = _fit_ols_single_covariate(bklg[:i], revs[:i])
        p_cov = a + b * bklg[i]
        cov_errs.append(abs(actual - p_cov))
        # True empirical 80th-percentile conformal residual half-width from training window
        train_res = sorted(abs(revs[k] - (a + b * bklg[k])) for k in range(i))
        idx_80 = min(len(train_res) - 1, int(Decimal("0.80") * Decimal(len(train_res))))
        half_width = train_res[idx_80]
        if abs(actual - p_cov) <= half_width:
            cov_covered_80 += 1

    n_eval = Decimal(len(snaive_errs))
    mae_snaive = _q2(sum(snaive_errs, Decimal("0")) / n_eval)
    mae_ets = _q2(sum(ets_errs, Decimal("0")) / n_eval)
    mae_cov = _q2(sum(cov_errs, Decimal("0")) / n_eval)
    best_simple = min(mae_snaive, mae_ets)
    gain_vs_best_simple = _q2(best_simple - mae_cov)
    empirical_cov_pct = _q2((Decimal(cov_covered_80) / n_eval) * Decimal("100"))

    return {
        "evaluated_holdout_quarters": len(snaive_errs),
        "seasonal_naive_mae_musd": str(mae_snaive),
        "additive_ets_mae_musd": str(mae_ets),
        "covariate_ols_mae_musd": str(mae_cov),
        "gain_vs_best_univariate_musd": str(gain_vs_best_simple),
        "covariate_80pct_interval_empirical_coverage_pct": str(empirical_cov_pct),
    }


def evaluate_model_card(card: dict[str, Any], bench: dict[str, Any]) -> dict[str, Any]:
    """Enforce local holdout evidence, reproducibility, interval calibration, and decision-materiality gates."""
    findings: list[str] = []
    if not card.get("evaluated_on_northstar_holdout", False):
        findings.append("EXTERNAL_BENCHMARK_NOT_LOCAL_EVIDENCE:zero_shot_leaderboard_does_not_replace_private_holdout")
        return {
            "card_id": card["card_id"],
            "model_family": card["model_family"],
            "decision": "BLOCKED_EXTERNAL_BENCHMARK_NOT_LOCAL_EVIDENCE",
            "findings": findings,
            "posting_authority_granted": False,
        }

    if not card.get("seed_reproducible", False):
        findings.append("REPRODUCIBILITY_FAILED:non_deterministic_runs")

    cov = Decimal(
        bench["covariate_80pct_interval_empirical_coverage_pct"]
        if card["incremental_mae_gain_vs_baseline_musd"] == "EXECUTED_FROM_LOCAL_BENCHMARK"
        else card["interval_80pct_empirical_coverage"]
    )
    if cov < Decimal("70.00") or cov > Decimal("95.00"):
        findings.append(f"INTERVAL_CALIBRATION_OUT_OF_BAND:empirical_80pct_coverage={cov}%")

    gain = Decimal(
        bench["gain_vs_best_univariate_musd"]
        if card["incremental_mae_gain_vs_baseline_musd"] == "EXECUTED_FROM_LOCAL_BENCHMARK"
        else card["incremental_mae_gain_vs_baseline_musd"]
    )
    if gain < Decimal("0.25"):
        findings.append(f"INSUFFICIENT_DECISION_VALUE:gain_musd={gain}<threshold_0.25")

    if any(f.startswith("REPRODUCIBILITY_FAILED") or f.startswith("INTERVAL_CALIBRATION") for f in findings):
        decision = "BLOCKED_UNREPRODUCIBLE_OR_MISCALIBRATED"
    elif any(f.startswith("INSUFFICIENT_DECISION_VALUE") for f in findings):
        decision = "BLOCKED_INSUFFICIENT_DECISION_VALUE_OVER_BASELINE"
    else:
        decision = "APPROVED_MODEL_COMPARISON_CARD"

    return {
        "card_id": card["card_id"],
        "model_family": card["model_family"],
        "decision": decision,
        "measured_gain_vs_baseline_musd": str(gain),
        "empirical_80pct_coverage_pct": str(cov),
        "annual_infra_cost_usd": card["annual_infra_cost_usd"],
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter40_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    bench = run_executed_offline_benchmark(
        payload["records"], payload["train_end_index"], payload["season_length"]
    )
    cards = [evaluate_model_card(c, bench) for c in payload["governance_candidates"]]
    summary = {
        "total_candidates": len(cards),
        "approved_cards": sum(1 for c in cards if c["decision"] == "APPROVED_MODEL_COMPARISON_CARD"),
        "blocked_cards": sum(1 for c in cards if c["decision"] != "APPROVED_MODEL_COMPARISON_CARD"),
        "posting_authority_granted_count": sum(1 for c in cards if c["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter40_forecast_model_selection",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "executed_offline_benchmark": bench,
        "results": cards,
        "summary": summary,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter40_lab()
    print(json.dumps({"benchmark": res["executed_offline_benchmark"], "summary": res["summary"]}, indent=2))
