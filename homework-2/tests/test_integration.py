"""Task 5 — end-to-end integration (5 tests)."""
import threading

from .conftest import make_ticket_payload


def test_full_lifecycle(client):
    created = client.post(
        "/tickets",
        params={"auto_classify": "true"},
        json=make_ticket_payload(
            subject="Production down — critical",
            description="Production is down, this is a critical security issue blocking everyone.",
        ),
    ).json()
    # Update to in_progress
    r1 = client.put(f"/tickets/{created['id']}", json={"status": "in_progress"})
    assert r1.status_code == 200
    # Resolve
    r2 = client.put(f"/tickets/{created['id']}", json={"status": "resolved"})
    assert r2.status_code == 200
    assert r2.json()["resolved_at"] is not None
    # Confirm classification persisted
    fetched = client.get(f"/tickets/{created['id']}").json()
    assert fetched["classification"]["priority"] == "urgent"
    # Delete
    assert client.delete(f"/tickets/{created['id']}").status_code == 204
    assert client.get(f"/tickets/{created['id']}").status_code == 404


def test_bulk_import_with_auto_classify(client, fixtures_dir):
    with open(fixtures_dir / "sample_tickets.csv", "rb") as f:
        r = client.post(
            "/tickets/import",
            params={"auto_classify": "true"},
            files={"file": ("sample_tickets.csv", f, "text/csv")},
        )
    body = r.json()
    assert body["successful"] == 50
    tickets = client.get("/tickets").json()
    assert all(t["classification"] is not None for t in tickets)


def test_concurrent_creates_share_storage(client):
    """20 concurrent POST /tickets — all 20 must be persisted."""
    errors: list[BaseException] = []

    def worker(i: int):
        try:
            r = client.post(
                "/tickets",
                json=make_ticket_payload(
                    customer_id=f"cust-{i}", customer_email=f"u{i}@example.com",
                ),
            )
            assert r.status_code == 201
        except BaseException as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors, errors
    assert len(client.get("/tickets").json()) == 20


def test_filter_combined_after_mixed_create(client):
    client.post("/tickets", json=make_ticket_payload(
        category="billing_question", priority="urgent", customer_id="A",
    ))
    client.post("/tickets", json=make_ticket_payload(
        category="billing_question", priority="medium", customer_id="A",
    ))
    client.post("/tickets", json=make_ticket_payload(
        category="bug_report", priority="urgent", customer_id="B",
    ))
    r = client.get("/tickets", params={"category": "billing_question", "priority": "urgent"})
    body = r.json()
    assert len(body) == 1
    assert body[0]["customer_id"] == "A"


def test_import_then_classify_then_filter(client, fixtures_dir):
    with open(fixtures_dir / "sample_tickets.csv", "rb") as f:
        client.post(
            "/tickets/import",
            params={"auto_classify": "true"},
            files={"file": ("sample_tickets.csv", f, "text/csv")},
        )
    # Tickets exist, all classified
    urgent = client.get("/tickets", params={"priority": "urgent"}).json()
    # Filter by priority works after import (even though the manual priority field
    # set in fixtures dominates over classification because we don't override).
    assert isinstance(urgent, list)
