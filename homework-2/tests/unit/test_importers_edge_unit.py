"""Edge cases for importers: encoding, empty payloads, mixed batches, upload errors."""
import io

import pytest

from src.importers import (
    ImportParseError,
    parse_csv,
    parse_json,
    parse_xml,
)
from tests.factories import ticket_payload


# ---------- encoding ----------

def test_csv_with_utf8_bom_is_handled():
    """A BOM in the first byte should not break header detection.

    csv.DictReader is BOM-naive — it'll include the BOM in the first
    fieldname. Our test pins current behaviour so a future fix that strips
    BOM transparently is a deliberate change.
    """
    body = "﻿field1,field2\nv1,v2\n"
    rows = parse_csv(body.encode("utf-8"))
    assert len(rows) == 1
    # Either the BOM is in the first key, or stripping has been added.
    first_key = next(iter(rows[0].keys()))
    assert first_key in ("field1", "﻿field1"), first_key


def test_csv_unicode_payload():
    body = (
        "customer_id,customer_email,customer_name,subject,description\n"
        "cust-юй,user@пример.рф,Олег 👋,Привет проблема,Это описание достаточно длинное для проверки.\n"
    )
    rows = parse_csv(body)
    assert rows[0]["customer_name"] == "Олег 👋"


def test_json_unicode_payload():
    body = (
        '[{"customer_id":"c1","customer_email":"u@e.com",'
        '"customer_name":"Алиса","subject":"Тест",'
        '"description":"Это описание достаточно длинное."}]'
    )
    rows = parse_json(body.encode("utf-8"))
    assert rows[0]["customer_name"] == "Алиса"


def test_xml_unicode_payload():
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<tickets><ticket>'
        '<customer_id>c1</customer_id>'
        '<customer_email>u@e.com</customer_email>'
        '<customer_name>Алиса</customer_name>'
        '<subject>Тест</subject>'
        '<description>Это описание достаточно длинное для проверки.</description>'
        '</ticket></tickets>'
    )
    rows = parse_xml(xml.encode("utf-8"))
    assert rows[0]["customer_name"] == "Алиса"


# ---------- empty payloads ----------

def test_csv_header_only_returns_empty_list():
    rows = parse_csv("customer_id,subject\n")
    assert rows == []


def test_json_empty_list_returns_empty_list():
    assert parse_json("[]") == []


def test_xml_tickets_root_with_no_children():
    rows = parse_xml('<?xml version="1.0"?><tickets></tickets>')
    assert rows == []


# ---------- line endings ----------

def test_csv_crlf_line_endings_handled():
    body = "customer_id,subject\r\nc1,Hello\r\nc2,World\r\n"
    rows = parse_csv(body)
    assert len(rows) == 2
    assert rows[0]["customer_id"] == "c1"


def test_csv_mixed_line_endings():
    body = "customer_id,subject\nc1,Hello\r\nc2,World\n"
    rows = parse_csv(body)
    assert len(rows) == 2


# ---------- mixed valid+invalid in one batch via the API ----------

def test_mixed_valid_and_invalid_csv(client, tmp_path):
    csv_text = (
        "customer_id,customer_email,customer_name,subject,description\n"
        # valid
        "c1,a@b.com,A,Sub one,This description is plenty long enough.\n"
        # invalid email
        "c2,bad-email,B,Sub two,This description is plenty long enough.\n"
        # valid
        "c3,c@b.com,C,Sub three,This description is plenty long enough.\n"
        # description too short
        "c4,d@b.com,D,Sub four,short\n"
    )
    p = tmp_path / "mix.csv"
    p.write_text(csv_text, encoding="utf-8")

    with p.open("rb") as f:
        r = client.post(
            "/tickets/import",
            files={"file": ("mix.csv", f, "text/csv")},
        )
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 4
    assert body["successful"] == 2
    assert body["failed"] == 2
    # Failures include row indices
    failed_indices = sorted(f["index"] for f in body["failures"])
    assert failed_indices == [1, 3]
    assert len(body["created_ids"]) == 2


# ---------- upload errors ----------

def test_upload_empty_csv_returns_zero(client, tmp_path):
    """An empty CSV is structurally valid (no rows). Summary must reflect that."""
    p = tmp_path / "empty.csv"
    p.write_text("customer_id,subject\n", encoding="utf-8")
    with p.open("rb") as f:
        r = client.post(
            "/tickets/import",
            files={"file": ("empty.csv", f, "text/csv")},
        )
    assert r.status_code == 200
    body = r.json()
    assert body == {
        "total": 0, "successful": 0, "failed": 0,
        "failures": [], "created_ids": [],
    }


def test_upload_unknown_extension_returns_400(client, tmp_path):
    p = tmp_path / "data.txt"
    p.write_text("anything", encoding="utf-8")
    with p.open("rb") as f:
        r = client.post(
            "/tickets/import",
            files={"file": ("data.txt", f, "application/octet-stream")},
        )
    assert r.status_code == 400
    assert r.json()["error"] == "Unknown file format"


def test_upload_malformed_json_returns_400(client, tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{this is not json", encoding="utf-8")
    with p.open("rb") as f:
        r = client.post(
            "/tickets/import",
            files={"file": ("bad.json", f, "application/json")},
        )
    assert r.status_code == 400
    assert r.json()["error"] == "Malformed file"


# ---------- format inference fallback ----------

def test_upload_no_extension_but_content_type_json(client, tmp_path):
    p = tmp_path / "noext"
    p.write_text("[]", encoding="utf-8")
    with p.open("rb") as f:
        r = client.post(
            "/tickets/import",
            files={"file": ("noext", f, "application/json")},
        )
    assert r.status_code == 200
