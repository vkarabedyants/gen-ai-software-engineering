"""Task 1 — REST endpoints for tickets (11 tests)."""
from .conftest import make_ticket_payload


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_create_ticket_minimum(client):
    r = client.post("/tickets", json=make_ticket_payload())
    assert r.status_code == 201, r.text
    body = r.json()
    assert "id" in body
    assert body["status"] == "new"
    assert body["created_at"]


def test_list_empty(client):
    r = client.get("/tickets")
    assert r.status_code == 200
    assert r.json() == []


def test_list_after_create(client):
    client.post("/tickets", json=make_ticket_payload())
    client.post("/tickets", json=make_ticket_payload(customer_id="cust-002"))
    r = client.get("/tickets")
    assert len(r.json()) == 2


def test_get_by_id(client):
    created = client.post("/tickets", json=make_ticket_payload()).json()
    r = client.get(f"/tickets/{created['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]


def test_get_404(client):
    r = client.get("/tickets/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404


def test_update_fields(client):
    created = client.post("/tickets", json=make_ticket_payload()).json()
    r = client.put(
        f"/tickets/{created['id']}",
        json={"status": "in_progress", "assigned_to": "agent-42"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "in_progress"
    assert body["assigned_to"] == "agent-42"
    assert body["updated_at"] >= created["updated_at"]


def test_update_resolved_sets_resolved_at(client):
    created = client.post("/tickets", json=make_ticket_payload()).json()
    r = client.put(f"/tickets/{created['id']}", json={"status": "resolved"})
    assert r.status_code == 200
    assert r.json()["resolved_at"] is not None


def test_delete(client):
    created = client.post("/tickets", json=make_ticket_payload()).json()
    r = client.delete(f"/tickets/{created['id']}")
    assert r.status_code == 204
    assert client.get(f"/tickets/{created['id']}").status_code == 404


def test_delete_404(client):
    r = client.delete("/tickets/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404


def test_filter_combined(client):
    client.post(
        "/tickets",
        json=make_ticket_payload(
            customer_id="cust-A", category="billing_question", priority="urgent",
        ),
    )
    client.post(
        "/tickets",
        json=make_ticket_payload(
            customer_id="cust-A", category="technical_issue", priority="medium",
        ),
    )
    client.post(
        "/tickets",
        json=make_ticket_payload(
            customer_id="cust-B", category="billing_question", priority="urgent",
        ),
    )
    r = client.get("/tickets", params={"category": "billing_question", "priority": "urgent"})
    body = r.json()
    assert len(body) == 2
    assert {t["customer_id"] for t in body} == {"cust-A", "cust-B"}
