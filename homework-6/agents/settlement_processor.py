"""Agent 3 of the pipeline: **Settlement Processor**.

Turns an approved/reviewed transaction into a settlement record: it computes a
fee (wire transfers carry a small percentage fee with a floor) and the net
amount that actually moves, using exact :class:`~decimal.Decimal` arithmetic with
``ROUND_HALF_UP``.

Transactions the fraud detector marked ``hold`` are **not** settled — they are
parked as ``held_for_review`` so a human can decide. Refunds (negative amounts)
settle without a fee and move value back to the source.
"""

from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.money import parse_money, quantize_money  # noqa: E402

AGENT_NAME = "settlement_processor"

WIRE_FEE_RATE = Decimal("0.001")  # 0.1%
MIN_WIRE_FEE = Decimal("1.00")


def compute_fee(amount: Decimal, transaction_type: str) -> Decimal:
    """Return the settlement fee for a transaction.

    Wire transfers pay ``max(0.1%, $1.00)``; everything else is free. Refunds /
    non-positive amounts never incur a fee.

    >>> compute_fee(Decimal("25000.00"), "wire_transfer")
    Decimal('25.00')
    >>> compute_fee(Decimal("500.00"), "wire_transfer")
    Decimal('1.00')
    >>> compute_fee(Decimal("1500.00"), "transfer")
    Decimal('0.00')
    """
    if transaction_type != "wire_transfer" or amount <= 0:
        return Decimal("0.00")
    return quantize_money(max(MIN_WIRE_FEE, amount * WIRE_FEE_RATE))


def settle_transaction(data: dict) -> dict:
    """Produce a settlement result for one risk-scored transaction.

    >>> settle_transaction({"amount": "25000.00", "transaction_type": "wire_transfer",
    ...   "decision": "review"})
    {'fee': '25.00', 'net_amount': '24975.00', 'settlement_status': 'settled'}
    >>> settle_transaction({"amount": "75000.00", "transaction_type": "wire_transfer",
    ...   "decision": "hold"})["settlement_status"]
    'held_for_review'
    """
    if data.get("decision") == "hold":
        return {"fee": "0.00", "net_amount": "0.00", "settlement_status": "held_for_review"}

    amount = parse_money(data["amount"])
    fee = compute_fee(amount, data.get("transaction_type", ""))
    # Fee reduces the magnitude of the movement; keep the sign for refunds.
    net = amount - fee if amount >= 0 else amount + fee
    return {
        "fee": str(fee),
        "net_amount": str(quantize_money(net)),
        "settlement_status": "settled",
    }


def process(data: dict) -> dict:
    """Annotate a risk-scored payload with settlement fields and final status."""
    result = settle_transaction(data)
    data.update(result)
    data["status"] = result["settlement_status"]
    return data
