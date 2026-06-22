"""Unit tests for the file-based message protocol (common.messages)."""

from __future__ import annotations

import re

from common.messages import (
    ENVELOPE_FIELDS,
    make_envelope,
    move_message,
    new_message_id,
    read_message,
    read_messages,
    utc_now_iso,
    write_message,
)


def test_utc_now_iso_shape():
    assert re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", utc_now_iso())


def test_new_message_id_is_uuid4_like():
    mid = new_message_id()
    assert re.match(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-", mid)


def test_make_envelope_has_all_fields_and_defaults():
    env = make_envelope(
        source_agent="a", target_agent="b", message_type="transaction", data={"x": 1}
    )
    assert set(env) == set(ENVELOPE_FIELDS)
    assert env["message_id"] and env["timestamp"].endswith("Z")


def test_make_envelope_accepts_explicit_id_and_timestamp():
    env = make_envelope(
        source_agent="a", target_agent="b", message_type="t", data={},
        message_id="mid", timestamp="2026-01-01T00:00:00Z",
    )
    assert env["message_id"] == "mid"
    assert env["timestamp"] == "2026-01-01T00:00:00Z"


def test_write_read_roundtrip(tmp_path):
    env = make_envelope(source_agent="a", target_agent="b", message_type="t",
                        data={"transaction_id": "TXN1"}, message_id="mid")
    path = write_message(tmp_path / "input", env)
    assert path.name == "mid.json"
    assert read_message(path) == env


def test_read_messages_sorted_by_txn_id(tmp_path):
    d = tmp_path / "out"
    for tid, mid in [("TXN003", "c"), ("TXN001", "a"), ("TXN002", "b")]:
        write_message(d, make_envelope(source_agent="s", target_agent="t",
                      message_type="x", data={"transaction_id": tid}, message_id=mid))
    ids = [e["data"]["transaction_id"] for e in read_messages(d)]
    assert ids == ["TXN001", "TXN002", "TXN003"]


def test_read_messages_missing_dir_returns_empty(tmp_path):
    assert read_messages(tmp_path / "nope") == []


def test_move_message(tmp_path):
    env = make_envelope(source_agent="a", target_agent="b", message_type="t",
                        data={}, message_id="mid")
    src = write_message(tmp_path / "input", env)
    moved = move_message(src, tmp_path / "processing")
    assert not src.exists()
    assert moved.exists() and moved.parent.name == "processing"
