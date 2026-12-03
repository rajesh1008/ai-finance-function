"""Explicit decimal boundaries; this teaching ledger supports 2-decimal currencies."""

from decimal import Decimal, InvalidOperation

CURRENCIES = frozenset({"USD", "EUR"})
CENT = Decimal("0.01")


def money(raw: str, currency: str = "USD") -> Decimal:
    """Parse a non-negative money string without rounding away bad evidence.

    Floats are rejected even if they happen to be representable. Exponents,
    comma separators, NaN, infinities and fractional minor units are rejected.
    Precision/rounding policy for other currencies belongs in another adapter.
    """
    if currency not in CURRENCIES:
        raise ValueError("unsupported_currency")
    if not isinstance(raw, str) or not raw or raw != raw.strip():
        raise ValueError("amount_must_be_canonical_string")
    if not all(ch.isascii() and (ch.isdigit() or ch == ".") for ch in raw):
        raise ValueError("invalid_amount")
    if raw.count(".") > 1 or raw.startswith(".") or raw.endswith("."):
        raise ValueError("invalid_amount")
    if "." in raw and len(raw.split(".")[1]) > 2:
        raise ValueError("fractional_minor_unit")
    try:
        value = Decimal(raw)
    except InvalidOperation as error:
        raise ValueError("invalid_amount") from error
    if not value.is_finite() or value < 0:
        raise ValueError("invalid_amount")
    if value > Decimal("999999999999999.99"):
        raise ValueError("amount_out_of_lab_range")
    return value.quantize(CENT)


def formatted(value: Decimal) -> str:
    return format(value, ".2f")
