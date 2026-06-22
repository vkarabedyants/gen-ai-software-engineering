"""Money and currency helpers for the banking pipeline.

Monetary values are **always** parsed from strings into :class:`decimal.Decimal`
and quantized to 2 places with ``ROUND_HALF_UP`` — never ``float`` (floats lose
cents). Amount *strings* are validated against a strict regex so junk like
``"1,000"`` or ``"12.345"`` or ``"abc"`` is rejected instead of silently coerced.

Currency codes are checked against a curated subset of ISO 4217.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

#: Strict money string: optional leading minus, digits, optional exactly-2 decimals.
#: Examples accepted: "0", "1500", "1500.00", "-100.00", "9999.99".
#: Rejected: "1,500", "12.3", "12.345", "", " 5 ", "1e3", "abc".
_AMOUNT_RE = re.compile(r"^-?\d+(\.\d{2})?$")

#: Two-decimal quantum used everywhere money is rounded.
CENTS = Decimal("0.01")

#: Curated ISO 4217 alphabetic codes (the ones a teaching pipeline realistically
#: sees). "XYZ" is intentionally absent so the sample's bad record is rejected.
ISO_4217_CURRENCIES = frozenset(
    {
        "USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD", "CNY", "HKD",
        "SGD", "SEK", "NOK", "DKK", "PLN", "CZK", "HUF", "ILS", "MXN", "BRL",
        "ZAR", "INR", "KRW", "TRY", "AED", "SAR",
    }
)


class MoneyError(ValueError):
    """Raised when a money string cannot be parsed safely."""


def parse_money(value: str) -> Decimal:
    """Parse a money *string* into a 2-decimal :class:`Decimal`.

    >>> parse_money("1500.00")
    Decimal('1500.00')
    >>> parse_money("9999.99")
    Decimal('9999.99')
    >>> parse_money("-100.00")
    Decimal('-100.00')

    :raises MoneyError: for non-strings, the wrong shape, or unparseable values.
    """
    if not isinstance(value, str):
        raise MoneyError(f"amount must be a string, got {type(value).__name__}")
    if not _AMOUNT_RE.match(value):
        raise MoneyError(f"malformed amount: {value!r}")
    try:
        return Decimal(value).quantize(CENTS, rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:  # pragma: no cover - regex makes this unreachable
        raise MoneyError(f"unparseable amount: {value!r}") from exc


def quantize_money(amount: Decimal) -> Decimal:
    """Round a Decimal to 2 places with ROUND_HALF_UP.

    >>> quantize_money(Decimal("1.005"))
    Decimal('1.01')
    >>> quantize_money(Decimal("2.5"))
    Decimal('2.50')
    """
    return amount.quantize(CENTS, rounding=ROUND_HALF_UP)


def is_valid_currency(code: object) -> bool:
    """Return True iff ``code`` is a known ISO 4217 alphabetic code.

    >>> is_valid_currency("USD")
    True
    >>> is_valid_currency("XYZ")
    False
    >>> is_valid_currency("usd")
    False
    >>> is_valid_currency(None)
    False
    """
    return isinstance(code, str) and code in ISO_4217_CURRENCIES


def format_money(amount: Decimal, currency: str) -> str:
    """Render an amount for human-facing summaries, e.g. ``"1500.00 USD"``.

    >>> format_money(Decimal("1500.00"), "USD")
    '1500.00 USD'
    """
    return f"{quantize_money(amount)} {currency}"
