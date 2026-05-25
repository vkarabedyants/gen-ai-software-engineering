"""Task 1 — Core API endpoints."""
import re


def _deposit(client, account="ACC-12345", amount=100.00, currency="USD"):
    resp = client.post("/transactions", json={
        "toAccount": account, "amount": amount,
        "currency": currency, "type": "deposit",
    })
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_create_deposit_returns_full_model(client):
    body = _deposit(client)
    assert set(body.keys()) >= {
        "id", "fromAccount", "toAccount", "amount", "currency",
        "type", "timestamp", "status",
    }
    assert re.match(r"^[0-9a-f-]{36}$", body["id"])
    assert body["fromAccount"] is None
    assert body["toAccount"] == "ACC-12345"
    assert body["amount"] == 100.0
    assert body["currency"] == "USD"
    assert body["type"] == "deposit"
    assert body["status"] == "completed"
    # ISO 8601: must parse
    assert "T" in body["timestamp"]


def test_create_transfer(client):
    r = client.post("/transactions", json={
        "fromAccount": "ACC-12345", "toAccount": "ACC-67890",
        "amount": 100.50, "currency": "USD", "type": "transfer",
    })
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["type"] == "transfer"
    assert body["amount"] == 100.5


def test_create_withdrawal(client):
    r = client.post("/transactions", json={
        "fromAccount": "ACC-12345",
        "amount": 50.25, "currency": "USD", "type": "withdrawal",
    })
    assert r.status_code == 201, r.text
    assert r.json()["toAccount"] is None


def test_list_transactions_empty(client):
    r = client.get("/transactions")
    assert r.status_code == 200
    assert r.json() == []


def test_list_transactions_returns_created(client):
    _deposit(client)
    _deposit(client, account="ACC-67890", amount=200)
    r = client.get("/transactions")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_get_transaction_by_id(client):
    created = _deposit(client)
    r = client.get(f"/transactions/{created['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]


def test_get_transaction_404(client):
    r = client.get("/transactions/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404


def test_account_balance_empty(client):
    r = client.get("/accounts/ACC-12345/balance")
    assert r.status_code == 200
    assert r.json() == {"accountId": "ACC-12345", "balances": {}}


def test_account_balance_after_mixed_ops(client):
    # 1000 deposit, 100.50 transfer out, 50.25 withdrawal => 849.25
    _deposit(client, amount=1000)
    client.post("/transactions", json={
        "fromAccount": "ACC-12345", "toAccount": "ACC-67890",
        "amount": 100.50, "currency": "USD", "type": "transfer",
    })
    client.post("/transactions", json={
        "fromAccount": "ACC-12345",
        "amount": 50.25, "currency": "USD", "type": "withdrawal",
    })
    r = client.get("/accounts/ACC-12345/balance")
    assert r.status_code == 200
    assert r.json() == {
        "accountId": "ACC-12345",
        "balances": {"USD": 849.25},
    }


def test_account_balance_multi_currency(client):
    _deposit(client, account="ACC-67890", amount=500, currency="USD")
    _deposit(client, account="ACC-67890", amount=300, currency="EUR")
    r = client.get("/accounts/ACC-67890/balance")
    assert r.status_code == 200
    assert r.json()["balances"] == {"USD": 500.0, "EUR": 300.0}
