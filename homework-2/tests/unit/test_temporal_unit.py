"""Temporal invariants on Ticket timestamps."""
from datetime import datetime, timezone
import time

from tests.factories import ticket_payload


def _parse(ts: str) -> datetime:
    # FastAPI serialises with ISO 8601, e.g. "2026-05-25T12:00:00Z" or "+00:00"
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def test_created_at_le_updated_at_on_create(client):
    body = client.post("/tickets", json=ticket_payload()).json()
    created = _parse(body["created_at"])
    updated = _parse(body["updated_at"])
    assert created <= updated


def test_resolved_at_is_null_on_create(client):
    body = client.post("/tickets", json=ticket_payload()).json()
    assert body["resolved_at"] is None


def test_updated_at_changes_on_put(client):
    body = client.post("/tickets", json=ticket_payload()).json()
    time.sleep(0.001)
    r = client.put(f"/tickets/{body['id']}", json={"assigned_to": "agent-42"})
    new_updated = _parse(r.json()["updated_at"])
    old_updated = _parse(body["updated_at"])
    assert new_updated > old_updated


def test_resolved_at_set_only_when_status_becomes_resolved(client):
    created = client.post("/tickets", json=ticket_payload()).json()
    # PUT in_progress → resolved_at still null
    r1 = client.put(f"/tickets/{created['id']}", json={"status": "in_progress"})
    assert r1.json()["resolved_at"] is None
    # PUT resolved → resolved_at populated
    r2 = client.put(f"/tickets/{created['id']}", json={"status": "resolved"})
    assert r2.json()["resolved_at"] is not None


def test_resolved_at_not_overwritten_on_further_updates(client):
    created = client.post("/tickets", json=ticket_payload()).json()
    r1 = client.put(f"/tickets/{created['id']}", json={"status": "resolved"})
    first_resolved_at = r1.json()["resolved_at"]
    time.sleep(0.001)
    # Touching a different field must not reset resolved_at
    r2 = client.put(f"/tickets/{created['id']}", json={"assigned_to": "agent-42"})
    assert r2.json()["resolved_at"] == first_resolved_at


def test_created_at_is_utc(client):
    body = client.post("/tickets", json=ticket_payload()).json()
    parsed = _parse(body["created_at"])
    assert parsed.tzinfo is not None
    assert parsed.utcoffset().total_seconds() == 0
