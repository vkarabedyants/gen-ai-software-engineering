"""JSON import (5 tests)."""


def _upload(client, path, *, name="sample_tickets.json", content_type="application/json"):
    with open(path, "rb") as f:
        return client.post(
            "/tickets/import",
            files={"file": (name, f, content_type)},
        )


def test_json_bulk_import_summary(client, fixtures_dir):
    r = _upload(client, fixtures_dir / "sample_tickets.json")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 20
    assert body["successful"] == 20
    assert body["failed"] == 0


def test_json_invalid_rows_reported(client, fixtures_dir):
    r = _upload(client, fixtures_dir / "invalid_tickets.json")
    assert r.status_code == 200
    body = r.json()
    assert body["failed"] >= 1
    fields_reported = {d["field"] for f in body["failures"] for d in f["details"]}
    assert any("customer_email" in f or "subject" in f for f in fields_reported)


def test_json_malformed_returns_400(client, fixtures_dir):
    r = _upload(client, fixtures_dir / "malformed.json")
    assert r.status_code == 400
    body = r.json()
    assert body["error"] == "Malformed file"


def test_json_after_import_metadata_preserved(client, fixtures_dir):
    _upload(client, fixtures_dir / "sample_tickets.json")
    tickets = client.get("/tickets").json()
    assert all(t["metadata"]["source"] in
               {"web_form", "email", "api", "chat", "phone"} for t in tickets)


def test_json_single_object_payload(client, tmp_path):
    one = tmp_path / "one.json"
    one.write_text(
        '{"customer_id":"c1","customer_email":"a@b.com","customer_name":"A",'
        '"subject":"Sub","description":"This is a long enough description."}',
        encoding="utf-8",
    )
    with open(one, "rb") as f:
        r = client.post("/tickets/import", files={"file": ("one.json", f, "application/json")})
    body = r.json()
    assert body["total"] == 1 and body["successful"] == 1
