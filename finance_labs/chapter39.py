"""Chapter 39 companion lab: Point-in-time rolling-origin backtesting and leakage detection."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch39_rolling_backtest.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch39_rolling_backtest_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _ses_forecast(history: list[Decimal], alpha: Decimal = Decimal("0.50")) -> Decimal:
    """Simple Exponential Smoothing one-step-ahead forecast using exact Decimal arithmetic."""
    level = history[0]
    one_minus = Decimal("1.00") - alpha
    for y in history[1:]:
        level = alpha * y + one_minus * level
    return _q2(level)


def _compute_metrics(actuals: list[Decimal], preds: list[Decimal], insample_scale: Decimal) -> dict[str, Any]:
    abs_errs = [abs(a - p) for a, p in zip(actuals, preds)]
    mae = _q2(sum(abs_errs, Decimal("0.00")) / Decimal(len(abs_errs)))
    sum_actual = sum(actuals, Decimal("0.00"))
    wape = _q2((sum(abs_errs, Decimal("0.00")) / sum_actual) * Decimal("100"))
    mase = _q2(mae / insample_scale)
    has_zero_actual = any(a == Decimal("0.00") for a in actuals)
    mape: str | None = None
    if not has_zero_actual:
        pct_errs = [(abs(a - p) / a) * Decimal("100") for a, p in zip(actuals, preds)]
        mape = str(_q2(sum(pct_errs, Decimal("0.00")) / Decimal(len(pct_errs))))
    return {
        "mae_musd": str(mae),
        "wape_pct": str(wape),
        "mase": str(mase),
        "mape_pct": mape,
        "mape_undefined_due_to_zero": has_zero_actual,
    }


def evaluate_backtest_experiment(
    exp: dict[str, Any],
    records: list[dict[str, Any]],
    season_len: int,
) -> dict[str, Any]:
    """Run rolling-origin h=1 backtest and enforce temporal-order, data-vintage, and zero-safe metric gates."""
    findings: list[str] = []
    vintages = [Decimal(r["vintage_as_of_musd"]) for r in records]
    revs = [Decimal(r["revised_final_musd"]) for r in records]
    # True evaluation target is always final realized outcome (revised_final_musd)
    targets = revs

    # Compute in-sample seasonal naive scale over initial training window [0..9]
    insample_diffs = [abs(vintages[i] - vintages[i - season_len]) for i in range(season_len, 10)]
    insample_scale = sum(insample_diffs, Decimal("0.00")) / Decimal(len(insample_diffs))

    # Gate 1: Random split leakage
    if exp["split_mode"] != "rolling_origin":
        findings.append("TEMPORAL_SPLIT_LEAKAGE:random_shuffle_borrows_future_post_break_observations")
        return {
            "exp_id": exp["exp_id"],
            "label": exp["label"],
            "decision": "BLOCKED_TEMPORAL_SPLIT_LEAKAGE",
            "findings": findings,
            "posting_authority_granted": False,
        }

    # Gate 2: Data-vintage restatement leakage (Maya Chen catch)
    if exp["uses_revised_future_vintage"]:
        # Quantify how much revised vintage artificially lowers SES MAE on horizons t=11..18
        clean_preds = [_ses_forecast(vintages[:i]) for i in range(10, len(records))]
        leaky_preds = [_ses_forecast(revs[:i]) for i in range(10, len(records))]
        actual_eval = targets[10:]
        clean_m = _compute_metrics(actual_eval, clean_preds, insample_scale)
        leaky_m = _compute_metrics(actual_eval, leaky_preds, insample_scale)
        findings.append(
            f"DATA_VINTAGE_LEAKAGE:leaky_mae={leaky_m['mae_musd']},true_vintage_mae={clean_m['mae_musd']}"
        )
        return {
            "exp_id": exp["exp_id"],
            "label": exp["label"],
            "decision": "BLOCKED_DATA_VINTAGE_LEAKAGE",
            "leaky_metrics": leaky_m,
            "true_vintage_metrics": clean_m,
            "findings": findings,
            "posting_authority_granted": False,
        }

    # Execute clean point-in-time rolling-origin h=1 backtest over origins t=10..17 (8 test periods incl. break & zero)
    snaive_preds = [vintages[i - season_len] for i in range(10, len(records))]
    ses_preds = [_ses_forecast(vintages[:i]) for i in range(10, len(records))]
    actual_eval = targets[10:]

    snaive_m = _compute_metrics(actual_eval, snaive_preds, insample_scale)
    ses_m = _compute_metrics(actual_eval, ses_preds, insample_scale)

    # Gate 3: Zero-value MAPE metric check
    if exp["metric_policy"] == "MAPE_ONLY" and ses_m["mape_undefined_due_to_zero"]:
        findings.append("METRIC_DIVISION_BY_ZERO:MAPE_undefined_on_M15_zero_shutdown_month")
        return {
            "exp_id": exp["exp_id"],
            "label": exp["label"],
            "decision": "BLOCKED_ZERO_UNSAFE_MAPE_METRIC",
            "ses_metrics": ses_m,
            "findings": findings,
            "posting_authority_granted": False,
        }

    winner = "SES_ALPHA_0_50" if Decimal(ses_m["mae_musd"]) < Decimal(snaive_m["mae_musd"]) else "SEASONAL_NAIVE"
    return {
        "exp_id": exp["exp_id"],
        "label": exp["label"],
        "decision": "APPROVED_POINT_IN_TIME_ROLLING_BACKTEST",
        "evaluated_origins": len(actual_eval),
        "includes_structural_break": True,
        "includes_zero_actual": True,
        "seasonal_naive_metrics": snaive_m,
        "ses_metrics": ses_m,
        "best_method_on_mae": winner,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter39_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [
        evaluate_backtest_experiment(e, payload["records"], payload["season_length"])
        for e in payload["experiments"]
    ]
    summary = {
        "total_experiments": len(results),
        "approved_clean_backtests": sum(
            1 for r in results if r["decision"] == "APPROVED_POINT_IN_TIME_ROLLING_BACKTEST"
        ),
        "blocked_leaky_or_unsafe": sum(
            1 for r in results if r["decision"] != "APPROVED_POINT_IN_TIME_ROLLING_BACKTEST"
        ),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter39_rolling_origin_backtest",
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
    res = run_chapter39_lab()
    print(json.dumps(res["summary"], indent=2))
