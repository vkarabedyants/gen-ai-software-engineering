"""Parse user-supplied monetary amounts into integer cents.

Seeded defect (pre-pipeline):
  * SEC-1 (CRITICAL): ``parse_amount`` evaluated user input with ``eval()`` to
    support "expressions" like ``"10+5"``. That is arbitrary code execution —
    e.g. ``parse_amount("__import__('os').system('rm -rf ~')")``.

Fixed below: amounts are validated against a strict decimal pattern and parsed
with :class:`decimal.Decimal`. No code is ever evaluated.
"""
from __future__ import annotations

import re
from decimal import Decimal, ROUND_HALF_EVEN, InvalidOperation

# Up to 2 fractional digits, optional leading sign, no thousands separators.
_AMOUNT_RE = re.compile(r"^[+-]?\d+(\.\d{1,2})?$")


def parse_amount(text: str) -> int:
    """Convert a money string like ``"10"`` or ``"10.50"`` to integer cents.

    Rejects anything that is not a plain decimal number. Never evaluates input.

    >>> parse_amount("10")
    1000
    >>> parse_amount("10.50")
    1050
    """
    if not isinstance(text, str):
        raise TypeError("amount must be a string")
    cleaned = text.strip()
    if not _AMOUNT_RE.match(cleaned):
        raise ValueError(f"invalid amount: {text!r}")
    try:
        cents = (Decimal(cleaned) * 100).to_integral_value(rounding=ROUND_HALF_EVEN)
    except InvalidOperation:  # pragma: no cover - regex already guards this
        raise ValueError(f"invalid amount: {text!r}")
    return int(cents)


def format_cents(cents: int) -> str:
    """Render integer cents as a human string, e.g. ``1050`` -> ``"10.50"``."""
    sign = "-" if cents < 0 else ""
    cents = abs(int(cents))
    return f"{sign}{cents // 100}.{cents % 100:02d}"
