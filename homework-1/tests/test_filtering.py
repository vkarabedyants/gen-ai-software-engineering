"""Task 3 — filtering on GET /transactions."""
import pytest


@pytest.fixture
def seeded(client):
    client.post("/transactions", json={
        "toAccount": "ACC-12345", "amount": 1000,
        "currency": "USD", "type": "deposit",
    })
    client.post("/transactions", json={
        "fromAccount": "ACC-12345", "toAccount": "ACC-67890",
        "amount": 100.50, "currency": "USD", "type": "transfer",
    })
    client.post("/transactions", json={
        "fromAccount": "ACC-12345", "amount": 50.25,
        "currency": "USD", "type": "withdrawal",
    })
    client.post("/transactions", json={
        "toAccount": "ACC-99999", "amount": 500,
        "currency": "EUR", "type": "deposit",
    })
    return client


def test_no_filter_returns_all(seeded):
    r = seeded.get("/transactions")
    assert len(r.json()) == 4


def test_filter_by_account_includes_from_and_to(seeded):
    r = seeded.get("/transactions?accountId=ACC-12345")
    # deposit (to), transfer (from), withdrawal (from) — 3
    assert len(r.json()) == 3


def test_filter_by_other_account(seeded):
    r = seeded.get("/transactions?accountId=ACC-67890")
    assert len(r.json()) == 1
    assert r.json()[0]["type"] == "transfer"


def test_filter_by_type(seeded):
    r = seeded.get("/transactions?type=deposit")
    types = {t["type"] for t in r.json()}
    assert types == {"deposit"}
    assert len(r.json()) == 2


def test_filter_by_date_range_includes_recent(seeded):
    r = seeded.get("/transactions?from=2025-01-01&to=2099-12-31")
    assert len(r.json()) == 4


def test_filter_by_date_range_excludes_all(seeded):
    r = seeded.get("/transactions?from=1990-01-01&to=1990-12-31")
    assert len(r.json()) == 0


def test_filter_date_only_format_accepted(seeded):
    # Spec example uses date-only: ?from=2024-01-01&to=2024-01-31
    r = seeded.get("/transactions?from=2024-01-01&to=2099-01-01")
    assert r.status_code == 200


def test_filter_combined(seeded):
    r = seeded.get("/transactions?accountId=ACC-12345&type=withdrawal")
    body = r.json()
    assert len(body) == 1
    assert body[0]["type"] == "withdrawal"


def test_filter_combined_no_matches(seeded):
    r = seeded.get("/transactions?accountId=ACC-99999&type=transfer")
    assert r.json() == []
