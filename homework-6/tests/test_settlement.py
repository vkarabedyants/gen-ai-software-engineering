"""Unit tests for the Settlement Processor agent."""

from __future__ import annotations

from decimal import Decimal

from agents.settlement_processor import compute_fee, process, settle_transaction


def test_wire_fee_percentage():
    assert compute_fee(Decimal("25000.00"), "wire_transfer") == Decimal("25.00")


def test_wire_fee_floor():
    # 0.1% of 500 = 0.50, floored to the $1.00 minimum
    assert compute_fee(Decimal("500.00"), "wire_transfer") == Decimal("1.00")


def test_no_fee_for_non_wire():
    assert compute_fee(Decimal("1500.00"), "transfer") == Decimal("0.00")


def test_no_fee_for_non_positive():
    assert compute_fee(Decimal("-100.00"), "wire_transfer") == Decimal("0.00")


def test_settle_wire_nets_fee():
    r = settle_transaction({"amount": "25000.00", "transaction_type": "wire_transfer",
                            "decision": "review"})
    assert r == {"fee": "25.00", "net_amount": "24975.00", "settlement_status": "settled"}


def test_settle_plain_transfer_no_fee():
    r = settle_transaction({"amount": "1500.00", "transaction_type": "transfer",
                            "decision": "approve"})
    assert r["fee"] == "0.00" and r["net_amount"] == "1500.00"


def test_hold_is_not_settled():
    r = settle_transaction({"amount": "75000.00", "transaction_type": "wire_transfer",
                            "decision": "hold"})
    assert r["settlement_status"] == "held_for_review" and r["net_amount"] == "0.00"


def test_refund_keeps_negative_sign_and_no_fee():
    r = settle_transaction({"amount": "-100.00", "transaction_type": "refund",
                            "decision": "approve"})
    assert r["fee"] == "0.00" and r["net_amount"] == "-100.00"
    assert r["settlement_status"] == "settled"


def test_process_sets_status():
    data = {"amount": "1500.00", "transaction_type": "transfer", "decision": "approve"}
    process(data)
    assert data["status"] == "settled" and data["net_amount"] == "1500.00"
