"""Every error response must match the documented envelope.

Contract:
- HTTP 4xx body is always JSON object
- Must contain "error" (string)
- "details" (if present) is a list of {field, message} dicts
- "field" and "message" are non-empty strings
"""
from __future__ import annotations

from typing import Any

import pytest

from tests.factories import ticket_payload


def _assert_envelope(body: Any) -> None:
    assert isinstance(body, dict), body
    assert isinstance(body.get("error"), str) and body["error"]
    if "details" in body:
        assert isinstance(body["details"], list)
        for item in body["details"]:
            assert isinstance(item, dict)
            assert isinstance(item.get("field"), str) and item["field"]
            assert isinstance(item.get("message"), str) and item["message"]


# ----- 400 paths -----

def test_400_validation_envelope_on_create(client):
    r = client.post("/tickets", json=ticket_payload(customer_email="not-an-email"))
    assert r.status_code == 400
    _assert_envelope(r.json())


def test_400_envelope_on_unknown_field(client):
    r = client.post("/tickets", json=ticket_payload(unknown="x"))
    assert r.status_code == 400
    _assert_envelope(r.json())


def test_400_envelope_on_update_invalid_enum(client):
    created = client.post("/tickets", json=ticket_payload()).json()
    r = client.put(f"/tickets/{created['id']}", json={"status": "archived"})
    assert r.status_code == 400
    _assert_envelope(r.json())


def test_400_envelope_on_unknown_format_upload(client, tmp_path):
    p = tmp_path / "data.txt"
    p.write_text("anything", encoding="utf-8")
    with p.open("rb") as f:
        r = client.post("/tickets/import", files={"file": ("data.txt", f, "text/plain")})
    assert r.status_code == 400
    _assert_envelope(r.json())


def test_400_envelope_on_malformed_xml(client, tmp_path):
    p = tmp_path / "bad.xml"
    p.write_text("<tickets><broken>", encoding="utf-8")
    with p.open("rb") as f:
        r = client.post("/tickets/import", files={"file": ("bad.xml", f, "application/xml")})
    assert r.status_code == 400
    _assert_envelope(r.json())


# ----- 404 paths -----

@pytest.mark.parametrize("method,path", [
    ("get", "/tickets/00000000-0000-0000-0000-000000000000"),
    ("put", "/tickets/00000000-0000-0000-0000-000000000000"),
    ("delete", "/tickets/00000000-0000-0000-0000-000000000000"),
    ("post", "/tickets/00000000-0000-0000-0000-000000000000/auto-classify"),
])
def test_404_envelope_uniform(client, method, path):
    fn = getattr(client, method)
    kwargs = {"json": {}} if method in ("put", "post") else {}
    r = fn(path, **kwargs)
    assert r.status_code == 404
    _assert_envelope(r.json())


# ----- import summary failure entries also use the documented detail shape -----

def test_import_failure_details_share_envelope_shape(client, tmp_path):
    csv_text = (
        "customer_id,customer_email,customer_name,subject,description\n"
        "c1,not-an-email,N,Sub,This description is plenty long enough.\n"
    )
    p = tmp_path / "bad.csv"
    p.write_text(csv_text, encoding="utf-8")
    with p.open("rb") as f:
        r = client.post("/tickets/import", files={"file": ("bad.csv", f, "text/csv")})
    body = r.json()
    assert r.status_code == 200
    assert body["failed"] == 1
    fail = body["failures"][0]
    assert isinstance(fail["error"], str) and fail["error"]
    # Each failure embeds the same {field, message} shape used at top-level errors
    for d in fail["details"]:
        assert isinstance(d["field"], str) and d["field"]
        assert isinstance(d["message"], str) and d["message"]
