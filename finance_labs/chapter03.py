"""Reproduce Chapter 3 arithmetic; the input records are invented, not observations."""

import csv
import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from statistics import median

from .economics import business_case


def run() -> dict:
    root = Path(__file__).resolve().parents[1]
    fixture = root / "data" / "ch03_baseline_fixture.csv"
    with fixture.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    eligible = [r for r in rows if r["in_scope"] == "true"]
    completed = [r for r in eligible if r["status"] == "accepted"]

    def labor(row: dict) -> Decimal:
        return sum((Decimal(row[k]) for k in (
            "preparation_minutes", "review_minutes", "rework_minutes"
        )), Decimal(0))

    completed_labor = sum((labor(r) for r in completed), Decimal(0))
    eligible_labor = sum((labor(r) for r in eligible), Decimal(0))
    elapsed = [Decimal(r["elapsed_minutes_or_age"]) for r in completed]
    base = {
        "monthly_invoices": 41000,
        "before_minutes": "6.0",
        "after_minutes": "4.0",
        "review_minutes": "0.5",
        "cash_realization_fraction": "0.5",
        "loaded_hour_cost": "80.00",
        "monthly_operating_cost": "25000.00",
        "one_off_cost": "240000.00",
    }
    sensitivities = []
    for review in ("0.5", "1.0", "1.5"):
        inputs = dict(base, review_minutes=review)
        sensitivities.append({"assumptions": inputs, "result": business_case(**inputs)})
    half_scope = dict(base, monthly_invoices=20500)
    return {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "classification": "All records and USD operating assumptions are synthetic US-edition teaching fixtures, not observed outcomes or an FX conversion.",
        "currency": "USD",
        "reproduce": "python -m finance_labs.chapter03",
        "fixture": str(fixture.relative_to(root)),
        "fixture_sha256": hashlib.sha256(fixture.read_bytes()).hexdigest(),
        "fixture_arithmetic": {
            "unique_received": len(rows),
            "eligible_received": len(eligible),
            "out_of_scope_received": len(rows) - len(eligible),
            "eligible_completed_at_cutoff": len(completed),
            "eligible_open_at_cutoff": len(eligible) - len(completed),
            "completed_eligible_labor_minutes": str(completed_labor),
            "all_eligible_labor_observed_minutes": str(eligible_labor),
            "all_intake_labor_observed_minutes": str(sum((labor(r) for r in rows), Decimal(0))),
            "completed_eligible_mean_labor_minutes": str(completed_labor / len(completed)),
            "completed_eligible_median_labor_minutes": str(median([labor(r) for r in completed])),
            "observed_window_labor_per_completed_eligible_record_minutes": str(eligible_labor / len(completed)),
            "completed_eligible_mean_elapsed_minutes": str(sum(elapsed) / len(elapsed)),
            "completed_eligible_median_elapsed_minutes": str(median(elapsed)),
            "warning": "The 8.3-minute window burden includes work on an unfinished record; it is not mean lifetime labor per accepted invoice. Open-record elapsed values are ages, not completed lead times.",
        },
        "economics_review_sensitivity": sensitivities,
        "half_scope_scenario": {"assumptions": half_scope, "result": business_case(**half_scope)},
        "cash_conversion_break_even_fraction": str(Decimal("25000") / Decimal("82000")),
        "constant_monthly_net_cash_year_one_less_initial_investment": str(Decimal("16000") * 12 - Decimal("240000")),
        "sampling_miniature": {
            "note": "Separate invented population; not the eight-record fixture or measured company mix.",
            "baseline_population_weighted_minutes": str(Decimal("0.8") * 4 + Decimal("0.2") * 14),
            "equal_stratum_sample_unweighted_minutes": str((Decimal(4) + Decimal(14)) / 2),
            "after_at_baseline_weights_minutes": str(Decimal("0.8") * 3 + Decimal("0.2") * 12),
            "after_at_changed_mix_minutes": str(Decimal("0.9") * 3 + Decimal("0.1") * 12),
        },
    }


if __name__ == "__main__":
    result = run()
    output = Path(__file__).resolve().parents[1] / "outputs" / "ch03_baseline_checks.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
