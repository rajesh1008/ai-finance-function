"""Separate capacity released, realized cash and costs in a synthetic scenario."""

from decimal import Decimal
from .money import formatted


def business_case(*, monthly_invoices: int, before_minutes: str, after_minutes: str,
                  review_minutes: str, cash_realization_fraction: str,
                  loaded_hour_cost: str, monthly_operating_cost: str,
                  one_off_cost: str) -> dict:
    if not isinstance(monthly_invoices, int) or isinstance(monthly_invoices, bool) or monthly_invoices < 0:
        raise ValueError("invalid_volume")
    args = [before_minutes, after_minutes, review_minutes, cash_realization_fraction,
            loaded_hour_cost, monthly_operating_cost, one_off_cost]
    if not all(isinstance(x, str) for x in args):
        raise ValueError("parameters_must_be_decimal_strings")
    before, after, review, realized, rate, opex, investment = map(Decimal, args)
    if not all(x.is_finite() and x >= 0 for x in (before, after, review, realized, rate, opex, investment)):
        raise ValueError("non_finite_or_negative_assumption")
    if realized > 1:
        raise ValueError("cash_fraction_out_of_range")
    hours = Decimal(monthly_invoices) * (before - after - review) / Decimal(60)
    capacity_value = hours * rate
    # A negative capacity result is a cost; cash-realization assumptions cannot erase it.
    gross_cash = max(capacity_value, Decimal(0)) * realized + min(capacity_value, Decimal(0))
    net_cash = gross_cash - opex
    payback = investment / net_cash if net_cash > 0 else None
    return {
        "synthetic_assumptions": True,
        "currency": "USD",
        "capacity_hours_per_month": formatted(hours),
        "capacity_value_usd_per_month": formatted(capacity_value),
        "cash_realization_fraction": str(realized),
        "realized_gross_cash_usd_per_month": formatted(gross_cash),
        "net_cash_after_operating_cost_usd_per_month": formatted(net_cash),
        "payback_months": formatted(payback) if payback is not None else None,
        "note": "Capacity value is not realized cash. Cash conversion needs evidenced action; this scenario is fictional.",
    }
