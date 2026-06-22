"""Agent 2 of the pipeline: **Fraud Detector**.

Scores each *validated* transaction with a deterministic, additive risk model so
the outcome is fully testable signal-by-signal. The score maps to a band and a
decision:

* ``0–29``   → ``low``    → ``approve``
* ``30–59``  → ``medium`` → ``review``
* ``60+``    → ``high``   → ``hold``

Signals (points):

* amount > 50,000                → +50  ``very_high_value``
* amount > 10,000 (and ≤ 50,000) → +30  ``high_value``     (CTR reporting band)
* 9,000 ≤ amount < 10,000        → +25  ``possible_structuring`` (just under the
  $10k reporting threshold — classic smurfing signal)
* transaction hour in 00:00–05:59 → +15 ``off_hours``
* cross-border (non-US country or non-USD currency) → +20 ``cross_border``
* ``wire_transfer`` type          → +10 ``wire_transfer``
"""

from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.money import parse_money  # noqa: E402

AGENT_NAME = "fraud_detector"

HOME_COUNTRY = "US"
HOME_CURRENCY = "USD"

VERY_HIGH_VALUE = Decimal("50000")
HIGH_VALUE = Decimal("10000")
STRUCTURING_FLOOR = Decimal("9000")


def _hour_of(timestamp: str) -> int | None:
    """Extract the hour (0–23) from an ISO 8601 ``...THH:MM:SS...`` string."""
    try:
        return int(timestamp.split("T", 1)[1][:2])
    except (IndexError, ValueError):
        return None


def score_transaction(data: dict) -> dict:
    """Compute the risk score, band, decision and factor list for one txn.

    >>> r = score_transaction({"amount": "75000.00", "currency": "USD",
    ...   "transaction_type": "wire_transfer", "timestamp": "2026-03-16T10:00:00Z",
    ...   "metadata": {"country": "US"}})
    >>> r["risk_score"], r["risk_band"], r["decision"]
    (60, 'high', 'hold')
    >>> score_transaction({"amount": "1500.00", "currency": "USD",
    ...   "transaction_type": "transfer", "timestamp": "2026-03-16T09:00:00Z",
    ...   "metadata": {"country": "US"}})["decision"]
    'approve'
    """
    amount = abs(parse_money(data["amount"]))
    factors: list[str] = []
    score = 0

    if amount > VERY_HIGH_VALUE:
        score += 50
        factors.append("very_high_value")
    elif amount > HIGH_VALUE:
        score += 30
        factors.append("high_value")
    elif STRUCTURING_FLOOR <= amount < HIGH_VALUE:
        score += 25
        factors.append("possible_structuring")

    hour = _hour_of(data.get("timestamp", ""))
    if hour is not None and 0 <= hour <= 5:
        score += 15
        factors.append("off_hours")

    country = (data.get("metadata") or {}).get("country")
    if country != HOME_COUNTRY or data.get("currency") != HOME_CURRENCY:
        score += 20
        factors.append("cross_border")

    if data.get("transaction_type") == "wire_transfer":
        score += 10
        factors.append("wire_transfer")

    if score >= 60:
        band, decision = "high", "hold"
    elif score >= 30:
        band, decision = "medium", "review"
    else:
        band, decision = "low", "approve"

    return {
        "risk_score": score,
        "risk_band": band,
        "decision": decision,
        "risk_factors": factors,
    }


def process(data: dict) -> dict:
    """Annotate a validated message payload with risk fields and a new status."""
    result = score_transaction(data)
    data.update(result)
    data["status"] = {
        "approve": "risk_approved",
        "review": "risk_review",
        "hold": "risk_hold",
    }[result["decision"]]
    return data
