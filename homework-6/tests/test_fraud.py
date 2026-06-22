"""Unit tests for the Fraud Detector agent — signal-by-signal scoring."""

from __future__ import annotations

import pytest

from agents.fraud_detector import process, score_transaction


def txn(**over):
    base = {
        "amount": "1500.00",
        "currency": "USD",
        "transaction_type": "transfer",
        "timestamp": "2026-03-16T09:00:00Z",
        "metadata": {"country": "US"},
    }
    base.update(over)
    return base


def test_clean_transaction_low_risk_approve():
    r = score_transaction(txn())
    assert r["risk_score"] == 0 and r["risk_band"] == "low" and r["decision"] == "approve"
    assert r["risk_factors"] == []


def test_high_value_over_10k():
    r = score_transaction(txn(amount="25000.00"))
    assert "high_value" in r["risk_factors"] and r["risk_score"] == 30


def test_very_high_value_over_50k():
    r = score_transaction(txn(amount="75000.00", transaction_type="wire_transfer"))
    # 50 (very high) + 10 (wire) = 60 -> high/hold
    assert r["risk_score"] == 60 and r["decision"] == "hold"
    assert "very_high_value" in r["risk_factors"]


def test_structuring_just_under_10k():
    r = score_transaction(txn(amount="9999.99"))
    assert "possible_structuring" in r["risk_factors"] and r["risk_score"] == 25
    # exactly at the band floor still counts
    assert "possible_structuring" in score_transaction(txn(amount="9000.00"))["risk_factors"]


def test_amount_bands_are_mutually_exclusive():
    # 8999.99 is below the structuring floor -> no value factor
    r = score_transaction(txn(amount="8999.99"))
    assert not any(f in r["risk_factors"] for f in
                   ("very_high_value", "high_value", "possible_structuring"))


def test_off_hours():
    r = score_transaction(txn(timestamp="2026-03-16T02:47:00Z"))
    assert "off_hours" in r["risk_factors"] and r["risk_score"] == 15


@pytest.mark.parametrize("ts,flag", [("2026-03-16T00:00:00Z", True),
                                     ("2026-03-16T05:59:00Z", True),
                                     ("2026-03-16T06:00:00Z", False)])
def test_off_hours_boundaries(ts, flag):
    assert ("off_hours" in score_transaction(txn(timestamp=ts))["risk_factors"]) is flag


def test_cross_border_by_country():
    assert "cross_border" in score_transaction(txn(metadata={"country": "DE"}))["risk_factors"]


def test_cross_border_by_currency():
    assert "cross_border" in score_transaction(txn(currency="EUR"))["risk_factors"]


def test_wire_transfer_factor():
    assert "wire_transfer" in score_transaction(txn(transaction_type="wire_transfer"))["risk_factors"]


def test_combined_off_hours_and_cross_border():
    # EUR + 02:47 + DE: cross_border(20) + off_hours(15) = 35 -> review
    r = score_transaction(txn(amount="500.00", currency="EUR",
                              timestamp="2026-03-16T02:47:00Z", metadata={"country": "DE"}))
    assert r["risk_score"] == 35 and r["decision"] == "review"


def test_missing_or_bad_timestamp_no_off_hours():
    assert "off_hours" not in score_transaction(txn(timestamp="bad"))["risk_factors"]
    assert "off_hours" not in score_transaction(txn(timestamp=""))["risk_factors"]


def test_process_sets_status():
    data = txn(amount="75000.00", transaction_type="wire_transfer")
    process(data)
    assert data["status"] == "risk_hold" and data["decision"] == "hold"
