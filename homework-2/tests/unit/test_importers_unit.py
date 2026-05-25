"""Unit tests for src/importers.py — direct function calls."""
import pytest

from src.importers import (
    FORMAT_PARSERS,
    ImportParseError,
    _row_to_payload,
    _split_tags,
    detect_format,
    parse_csv,
    parse_json,
    parse_xml,
)


# ---------- _split_tags ----------

@pytest.mark.parametrize("raw,expected", [
    (None, []),
    ("", []),
    ("a,b,c", ["a", "b", "c"]),
    (" a , b , c ", ["a", "b", "c"]),
    (["x", " y ", "", "z"], ["x", "y", "z"]),
    ("only", ["only"]),
])
def test_split_tags_handles_string_list_and_blank(raw, expected):
    assert _split_tags(raw) == expected


# ---------- _row_to_payload ----------

def test_row_to_payload_lifts_metadata_fields():
    row = {
        "customer_id": "c1",
        "subject": "s",
        "source": "email",
        "browser": "Firefox",
        "device_type": "mobile",
    }
    payload = _row_to_payload(row)
    assert payload["customer_id"] == "c1"
    assert payload["metadata"] == {
        "source": "email", "browser": "Firefox", "device_type": "mobile",
    }
    # Flat metadata keys should not leak into top-level
    assert "source" not in payload and "browser" not in payload


def test_row_to_payload_drops_empty_values():
    row = {"customer_id": "c1", "browser": "", "source": None}
    payload = _row_to_payload(row)
    assert "browser" not in payload.get("metadata", {})
    # source is None → also dropped
    assert "metadata" not in payload or "source" not in payload["metadata"]


def test_row_to_payload_keeps_existing_nested_metadata():
    row = {
        "customer_id": "c1",
        "metadata": {"existing": "value"},
        "source": "chat",
    }
    payload = _row_to_payload(row)
    assert payload["metadata"]["existing"] == "value"
    assert payload["metadata"]["source"] == "chat"


def test_row_to_payload_tags_string_to_list():
    row = {"customer_id": "c1", "tags": "vip,trial"}
    payload = _row_to_payload(row)
    assert payload["tags"] == ["vip", "trial"]


# ---------- parse_csv ----------

def test_parse_csv_returns_list_of_dicts():
    text = "customer_id,subject\nc1,Hello\nc2,World\n"
    rows = parse_csv(text)
    assert len(rows) == 2
    assert rows[0]["customer_id"] == "c1"


def test_parse_csv_accepts_bytes():
    blob = b"customer_id,subject\nc1,Hello\n"
    rows = parse_csv(blob)
    assert rows[0]["customer_id"] == "c1"


def test_parse_csv_empty_returns_empty_list():
    rows = parse_csv("")
    assert rows == []


# ---------- parse_json ----------

def test_parse_json_list():
    rows = parse_json('[{"customer_id":"c1"},{"customer_id":"c2"}]')
    assert [r["customer_id"] for r in rows] == ["c1", "c2"]


def test_parse_json_single_object_wrapped_in_list():
    rows = parse_json('{"customer_id":"c1"}')
    assert rows == [{"customer_id": "c1"}]


def test_parse_json_invalid_raises_import_error():
    with pytest.raises(ImportParseError):
        parse_json("{not json")


def test_parse_json_non_list_non_dict_raises():
    with pytest.raises(ImportParseError):
        parse_json("42")


def test_parse_json_accepts_bytes():
    rows = parse_json(b'[{"customer_id":"c1"}]')
    assert rows[0]["customer_id"] == "c1"


# ---------- parse_xml ----------

def test_parse_xml_with_root_tickets():
    xml = """<?xml version="1.0"?>
<tickets>
  <ticket>
    <customer_id>c1</customer_id>
    <subject>Hi</subject>
    <tags><tag>vip</tag><tag>trial</tag></tags>
    <metadata><source>chat</source><device_type>mobile</device_type></metadata>
  </ticket>
</tickets>"""
    rows = parse_xml(xml)
    assert len(rows) == 1
    assert rows[0]["customer_id"] == "c1"
    assert rows[0]["tags"] == ["vip", "trial"]
    assert rows[0]["metadata"]["source"] == "chat"


def test_parse_xml_single_ticket_root():
    xml = "<ticket><customer_id>c1</customer_id></ticket>"
    rows = parse_xml(xml)
    assert len(rows) == 1
    assert rows[0]["customer_id"] == "c1"


def test_parse_xml_invalid_raises():
    with pytest.raises(ImportParseError):
        parse_xml("<broken><tag></broken>")


# ---------- detect_format ----------

@pytest.mark.parametrize("filename,content_type,expected", [
    ("data.csv", None, "csv"),
    ("data.json", None, "json"),
    ("data.xml", None, "xml"),
    ("DATA.CSV", None, "csv"),
    ("noext", "text/csv", "csv"),
    ("noext", "application/json", "json"),
    ("noext", "application/xml", "xml"),
    ("noext", None, None),
    ("", "image/png", None),
])
def test_detect_format(filename, content_type, expected):
    assert detect_format(filename, content_type) == expected


def test_format_parsers_table_complete():
    assert set(FORMAT_PARSERS) == {"csv", "json", "xml"}
