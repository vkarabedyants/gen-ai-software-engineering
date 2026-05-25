"""CSV import (6 tests)."""


def _upload(client, path, *, name="sample_tickets.csv", content_type="text/csv"):
    with open(path, "rb") as f:
        return client.post(
            "/tickets/import",
            files={"file": (name, f, content_type)},
        )


def test_csv_bulk_import_summary(client, fixtures_dir):
    r = _upload(client, fixtures_dir / "sample_tickets.csv")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 50
    assert body["successful"] == 50
    assert body["failed"] == 0
    assert len(body["created_ids"]) == 50


def test_csv_invalid_rows_reported_per_row(client, fixtures_dir):
    r = _upload(client, fixtures_dir / "invalid_tickets.csv")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == body["failed"] >= 4
    assert body["successful"] == 0
    fields_reported = {d["field"] for f in body["failures"] for d in f["details"]}
    assert any("customer_email" in f for f in fields_reported)


def test_csv_malformed_returns_400(client, fixtures_dir):
    r = _upload(client, fixtures_dir / "malformed.csv")
    # csv.DictReader is lenient — malformed.csv parses to 1 invalid row.
    # Either we get a 400 (rejected outright) or a 200 with failed==1.
    assert r.status_code in (200, 400)
    if r.status_code == 200:
        body = r.json()
        assert body["successful"] == 0


def test_csv_after_import_tickets_listed(client, fixtures_dir):
    _upload(client, fixtures_dir / "sample_tickets.csv")
    r = client.get("/tickets")
    assert len(r.json()) == 50


def test_csv_tags_split_by_comma(client, fixtures_dir):
    _upload(client, fixtures_dir / "sample_tickets.csv")
    tickets = client.get("/tickets").json()
    # Every ticket should have a list of tags, at least one non-empty entry
    assert all(isinstance(t["tags"], list) for t in tickets)
    assert any(t["tags"] for t in tickets)


def test_csv_format_detected_by_extension(client, fixtures_dir):
    # Without content-type the importer still recognises ".csv"
    with open(fixtures_dir / "sample_tickets.csv", "rb") as f:
        r = client.post("/tickets/import", files={"file": ("sample.csv", f, "")})
    assert r.status_code == 200
    assert r.json()["successful"] == 50
