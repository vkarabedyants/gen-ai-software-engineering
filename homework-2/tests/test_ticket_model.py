"""Task 1 (validation) — Ticket model rules (9 tests)."""
from .conftest import make_ticket_payload


def test_email_must_be_valid(client):
    r = client.post("/tickets", json=make_ticket_payload(customer_email="not-an-email"))
    assert r.status_code == 400
    assert any(d["field"].endswith("customer_email") for d in r.json()["details"])


def test_subject_min_length(client):
    r = client.post("/tickets", json=make_ticket_payload(subject=""))
    assert r.status_code == 400


def test_subject_max_length(client):
    r = client.post("/tickets", json=make_ticket_payload(subject="x" * 201))
    assert r.status_code == 400


def test_description_min_length(client):
    r = client.post("/tickets", json=make_ticket_payload(description="short"))
    assert r.status_code == 400


def test_description_max_length(client):
    r = client.post("/tickets", json=make_ticket_payload(description="x" * 2001))
    assert r.status_code == 400


def test_invalid_category(client):
    r = client.post("/tickets", json=make_ticket_payload(category="made_up"))
    assert r.status_code == 400


def test_invalid_priority(client):
    r = client.post("/tickets", json=make_ticket_payload(priority="super-urgent"))
    assert r.status_code == 400


def test_invalid_status(client):
    r = client.post("/tickets", json=make_ticket_payload(status="archived"))
    assert r.status_code == 400


def test_unknown_field_rejected(client):
    r = client.post("/tickets", json=make_ticket_payload(foo="bar"))
    assert r.status_code == 400
