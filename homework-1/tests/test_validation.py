"""Task 2 — validation rules and error response shape."""
import pytest


def _err_fields(payload):
    return {d["field"] for d in payload["details"]}


def test_error_response_shape(client):
    r = client.post("/transactions", json={
        "toAccount": "ACC-12345", "amount": -10,
        "currency": "USD", "type": "deposit",
    })
    assert r.status_code == 400
    body = r.json()
    assert body["error"] == "Validation failed"
    assert isinstance(body["details"], list)
    for item in body["details"]:
        assert "field" in item
        assert "message" in item


@pytest.mark.parametrize(
    "amount,reason",
    [(-1, "negative"), (0, "zero"), (10.123, "too many decimals")],
)
def test_invalid_amount(client, amount, reason):
    r = client.post("/transactions", json={
        "toAccount": "ACC-12345", "amount": amount,
        "currency": "USD", "type": "deposit",
    })
    assert r.status_code == 400, reason
    assert "amount" in _err_fields(r.json())


def test_invalid_currency(client):
    r = client.post("/transactions", json={
        "toAccount": "ACC-12345", "amount": 10,
        "currency": "XYZ", "type": "deposit",
    })
    assert r.status_code == 400
    assert "currency" in _err_fields(r.json())


def test_currency_case_insensitive_normalised(client):
    r = client.post("/transactions", json={
        "toAccount": "ACC-12345", "amount": 10,
        "currency": "usd", "type": "deposit",
    })
    assert r.status_code == 201
    assert r.json()["currency"] == "USD"


@pytest.mark.parametrize(
    "account", ["X-12345", "ACC12345", "ACC-AB", "ACC-", "12345"],
)
def test_invalid_account_format(client, account):
    r = client.post("/transactions", json={
        "toAccount": account, "amount": 10,
        "currency": "USD", "type": "deposit",
    })
    assert r.status_code == 400
    assert "toAccount" in _err_fields(r.json())


def test_invalid_type(client):
    r = client.post("/transactions", json={
        "toAccount": "ACC-12345", "amount": 10,
        "currency": "USD", "type": "oops",
    })
    assert r.status_code == 400
    assert "type" in _err_fields(r.json())


def test_transfer_requires_both_accounts(client):
    r = client.post("/transactions", json={
        "fromAccount": "ACC-12345", "amount": 10,
        "currency": "USD", "type": "transfer",
    })
    assert r.status_code == 400


def test_transfer_distinct_accounts(client):
    r = client.post("/transactions", json={
        "fromAccount": "ACC-12345", "toAccount": "ACC-12345",
        "amount": 10, "currency": "USD", "type": "transfer",
    })
    assert r.status_code == 400


def test_deposit_requires_to_account(client):
    r = client.post("/transactions", json={
        "fromAccount": "ACC-12345", "amount": 10,
        "currency": "USD", "type": "deposit",
    })
    assert r.status_code == 400


def test_withdrawal_requires_from_account(client):
    r = client.post("/transactions", json={
        "toAccount": "ACC-12345", "amount": 10,
        "currency": "USD", "type": "withdrawal",
    })
    assert r.status_code == 400


def test_balance_path_validates_account_format(client):
    r = client.get("/accounts/BAD-FORMAT/balance")
    assert r.status_code == 400


def test_filter_validates_account_format(client):
    r = client.get("/transactions?accountId=NOT-VALID-X-X")
    assert r.status_code == 400


def test_multiple_validation_errors_returned(client):
    r = client.post("/transactions", json={
        "toAccount": "BAD", "amount": -5,
        "currency": "ZZZ", "type": "deposit",
    })
    assert r.status_code == 400
    fields = _err_fields(r.json())
    assert {"toAccount", "amount", "currency"} <= fields
