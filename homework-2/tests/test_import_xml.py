"""XML import (5 tests)."""


def _upload(client, path, *, name="sample_tickets.xml", content_type="application/xml"):
    with open(path, "rb") as f:
        return client.post(
            "/tickets/import",
            files={"file": (name, f, content_type)},
        )


def test_xml_bulk_import_summary(client, fixtures_dir):
    r = _upload(client, fixtures_dir / "sample_tickets.xml")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 30
    assert body["successful"] == 30
    assert body["failed"] == 0


def test_xml_invalid_rows_reported(client, fixtures_dir):
    r = _upload(client, fixtures_dir / "invalid_tickets.xml")
    assert r.status_code == 200
    body = r.json()
    assert body["failed"] >= 1


def test_xml_malformed_returns_400(client, fixtures_dir):
    r = _upload(client, fixtures_dir / "malformed.xml")
    assert r.status_code == 400


def test_xml_tags_array_parsed(client, fixtures_dir):
    _upload(client, fixtures_dir / "sample_tickets.xml")
    tickets = client.get("/tickets").json()
    assert any(len(t["tags"]) >= 1 for t in tickets)


def test_xml_metadata_parsed(client, fixtures_dir):
    _upload(client, fixtures_dir / "sample_tickets.xml")
    tickets = client.get("/tickets").json()
    assert all(t["metadata"]["source"] for t in tickets)
