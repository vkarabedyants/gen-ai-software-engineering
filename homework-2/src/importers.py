"""Parse CSV / JSON / XML payloads into ticket-creation dicts.

These functions return plain dicts; the caller validates them as
``TicketCreate`` to leverage Pydantic's error messages.
"""
from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict, List
from xml.etree import ElementTree as ET


class ImportParseError(Exception):
    """Raised when the file cannot be parsed at all (malformed)."""


def _split_tags(raw: Any) -> List[str]:
    if raw is None or raw == "":
        return []
    if isinstance(raw, list):
        return [str(t).strip() for t in raw if str(t).strip()]
    return [t.strip() for t in str(raw).split(",") if t.strip()]


def _row_to_payload(row: Dict[str, Any]) -> Dict[str, Any]:
    """Normalise a flat dict into the nested TicketCreate shape."""
    metadata: Dict[str, Any] = {}
    for key in ("source", "browser", "device_type"):
        if key in row and row[key] not in (None, ""):
            metadata[key] = row[key]
    payload: Dict[str, Any] = {
        k: v for k, v in row.items()
        if k not in ("source", "browser", "device_type", "tags", "metadata")
        and v not in (None, "")
    }
    if "tags" in row:
        payload["tags"] = _split_tags(row["tags"])
    if "metadata" in row and isinstance(row["metadata"], dict):
        payload["metadata"] = {**row["metadata"], **metadata}
    elif metadata:
        payload["metadata"] = metadata
    return payload


def parse_csv(content: bytes | str) -> List[Dict[str, Any]]:
    text = content.decode("utf-8") if isinstance(content, bytes) else content
    try:
        reader = csv.DictReader(io.StringIO(text))
        return [_row_to_payload(row) for row in reader]
    except csv.Error as exc:  # malformed
        raise ImportParseError(f"CSV parse error: {exc}") from exc


def parse_json(content: bytes | str) -> List[Dict[str, Any]]:
    text = content.decode("utf-8") if isinstance(content, bytes) else content
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ImportParseError(f"JSON parse error: {exc}") from exc
    if isinstance(data, dict):
        # tolerate single-object JSON files
        data = [data]
    if not isinstance(data, list):
        raise ImportParseError("JSON top-level must be a list of tickets")
    return [_row_to_payload(row) if isinstance(row, dict) else {} for row in data]


def parse_xml(content: bytes | str) -> List[Dict[str, Any]]:
    text = content.decode("utf-8") if isinstance(content, bytes) else content
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ImportParseError(f"XML parse error: {exc}") from exc

    tickets: List[Dict[str, Any]] = []
    elements = root.findall("ticket") if root.tag == "tickets" else [root]
    for el in elements:
        flat: Dict[str, Any] = {}
        for child in el:
            if child.tag == "tags":
                flat["tags"] = [t.text or "" for t in child.findall("tag")] or _split_tags(child.text or "")
            elif child.tag == "metadata":
                meta: Dict[str, Any] = {}
                for m in child:
                    if m.text is not None:
                        meta[m.tag] = m.text
                flat["metadata"] = meta
            else:
                flat[child.tag] = child.text if child.text is not None else ""
        tickets.append(_row_to_payload(flat))
    return tickets


FORMAT_PARSERS = {
    "csv": parse_csv,
    "json": parse_json,
    "xml": parse_xml,
}


def detect_format(filename: str, content_type: str | None) -> str | None:
    name = (filename or "").lower()
    if name.endswith(".csv"):
        return "csv"
    if name.endswith(".json"):
        return "json"
    if name.endswith(".xml"):
        return "xml"
    ct = (content_type or "").lower()
    if "csv" in ct:
        return "csv"
    if "json" in ct:
        return "json"
    if "xml" in ct:
        return "xml"
    return None
