"""Unit tests for the Transaction Validator agent."""

from __future__ import annotations

import json

import pytest

from agents.transaction_validator import process, validate_transaction


def good_txn(**over):
    base = {
        "transaction_id": "TXN001",
        "timestamp": "2026-03-16T09:00:00Z",
        "source_account": "ACC-1001",
        "destination_account": "ACC-2001",
        "amount": "1500.00",
        "currency": "USD",
        "transaction_type": "transfer",
    }
    base.update(over)
    return base


def test_valid_transaction_passes():
    r = validate_transaction(good_txn())
    assert r["valid"] and r["status"] == "validated" and r["reasons"] == []


def test_unknown_currency_rejected():
    r = validate_transaction(good_txn(currency="XYZ"))
    assert not r["valid"]
    assert r["reasons"] == ["unknown currency: XYZ"]


def test_malformed_amount_rejected():
    r = validate_transaction(good_txn(amount="1,500"))
    assert not r["valid"]
    assert any("invalid amount" in x for x in r["reasons"])


def test_zero_amount_rejected():
    r = validate_transaction(good_txn(amount="0.00"))
    assert "zero amount not allowed" in r["reasons"]


def test_negative_amount_rejected_for_transfer():
    r = validate_transaction(good_txn(amount="-100.00", transaction_type="transfer"))
    assert "negative amount only allowed for refunds" in r["reasons"]


def test_negative_amount_allowed_for_refund():
    r = validate_transaction(good_txn(amount="-100.00", transaction_type="refund",
                                      currency="GBP"))
    assert r["valid"] and r["status"] == "validated"


@pytest.mark.parametrize("field", ["transaction_id", "amount", "currency",
                                   "source_account", "timestamp", "transaction_type"])
def test_missing_required_field_rejected(field):
    txn = good_txn()
    del txn[field]
    r = validate_transaction(txn)
    assert not r["valid"]
    assert any(f"missing field: {field}" in x for x in r["reasons"])


def test_multiple_reasons_accumulate():
    r = validate_transaction(good_txn(currency="XYZ", amount="0.00"))
    assert len(r["reasons"]) == 2


def test_process_annotates_payload():
    data = good_txn()
    process(data)
    assert data["status"] == "validated" and "rejection_reason" not in data
    bad = good_txn(currency="XYZ")
    process(bad)
    assert bad["status"] == "rejected" and "unknown currency: XYZ" in bad["rejection_reason"]


def test_cli_without_dry_run_errors():
    from agents.transaction_validator import main
    with pytest.raises(SystemExit):
        main([])  # argparse error: nothing to do


def test_dry_run_cli(capsys, tmp_path):
    from agents.transaction_validator import main
    sample = tmp_path / "s.json"
    sample.write_text(json.dumps([good_txn(), good_txn(transaction_id="TXN006",
                      currency="XYZ")]), encoding="utf-8")
    rc = main(["--dry-run", "--sample", str(sample)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "valid=1" in out and "invalid=1" in out
    assert "TXN006" in out
