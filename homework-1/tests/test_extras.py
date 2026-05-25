"""Task 4 — CSV export (option C) and rate limiting (option D)."""
import csv
import io


def test_csv_export_headers(client):
    r = client.get("/transactions/export?format=csv")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]


def test_csv_export_content(client):
    client.post("/transactions", json={
        "toAccount": "ACC-12345", "amount": 1000,
        "currency": "USD", "type": "deposit",
    })
    client.post("/transactions", json={
        "fromAccount": "ACC-12345", "toAccount": "ACC-67890",
        "amount": 100.50, "currency": "USD", "type": "transfer",
    })

    r = client.get("/transactions/export?format=csv")
    rows = list(csv.reader(io.StringIO(r.text)))
    # header + 2 rows
    assert len(rows) == 3
    assert rows[0] == [
        "id", "fromAccount", "toAccount", "amount", "currency",
        "type", "timestamp", "status",
    ]
    # Spot-check amount formatting
    assert rows[1][3] == "1000.00"
    assert rows[2][3] == "100.50"


def test_csv_export_invalid_format(client):
    r = client.get("/transactions/export?format=xml")
    assert r.status_code == 400


def test_rate_limit_triggers_429(limited_client):
    # limited_client has 3/minute. 4th request must hit 429.
    statuses = [limited_client.get("/health").status_code for _ in range(5)]
    assert statuses.count(200) == 3
    assert statuses.count(429) == 2


def test_rate_limit_429_response_shape(limited_client):
    for _ in range(3):
        limited_client.get("/health")
    r = limited_client.get("/health")
    assert r.status_code == 429
    body = r.json()
    # Either custom flat shape or fall back to default; allow both but require body
    assert "error" in body or "detail" in body
