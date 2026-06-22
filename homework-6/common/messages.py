"""File-based message protocol for the multi-agent pipeline.

Agents cooperate by passing JSON *message envelopes* through shared directories
(``shared/input`` → ``shared/processing`` → ``shared/output`` → ``shared/results``).
Each envelope follows the standard format from the spec:

    {
      "message_id": "<uuid4>",
      "timestamp": "2026-03-16T10:00:00Z",
      "source_agent": "transaction_validator",
      "target_agent": "fraud_detector",
      "message_type": "transaction",
      "data": { ... }
    }

The functions here are deliberately small and pure-ish so they can be unit
tested against a ``tmp_path`` instead of the real ``shared/`` tree.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

#: Order matters for callers building UIs/summaries.
ENVELOPE_FIELDS = (
    "message_id",
    "timestamp",
    "source_agent",
    "target_agent",
    "message_type",
    "data",
)


def utc_now_iso() -> str:
    """Current UTC time as an ISO 8601 string with a trailing ``Z``.

    >>> ts = utc_now_iso()
    >>> ts.endswith("Z") and "T" in ts
    True
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_message_id() -> str:
    """Return a fresh uuid4 string."""
    return str(uuid.uuid4())


def make_envelope(
    *,
    source_agent: str,
    target_agent: str,
    message_type: str,
    data: dict,
    message_id: str | None = None,
    timestamp: str | None = None,
) -> dict:
    """Build a standard message envelope.

    ``message_id`` / ``timestamp`` may be supplied for deterministic tests;
    otherwise a uuid4 and the current UTC time are used.

    >>> e = make_envelope(source_agent="a", target_agent="b",
    ...                    message_type="transaction", data={"x": 1},
    ...                    message_id="mid", timestamp="2026-01-01T00:00:00Z")
    >>> [e[k] for k in ("message_id", "source_agent", "target_agent")]
    ['mid', 'a', 'b']
    """
    return {
        "message_id": message_id or new_message_id(),
        "timestamp": timestamp or utc_now_iso(),
        "source_agent": source_agent,
        "target_agent": target_agent,
        "message_type": message_type,
        "data": data,
    }


def write_message(directory: Path, envelope: dict) -> Path:
    """Write ``envelope`` as ``<message_id>.json`` into ``directory``.

    Returns the path written. Creates the directory if needed.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{envelope['message_id']}.json"
    path.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
    return path


def read_message(path: Path) -> dict:
    """Load a single envelope from ``path``."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_messages(directory: Path) -> list[dict]:
    """Load all ``*.json`` envelopes in ``directory``, sorted by transaction id
    when present (stable, deterministic ordering for summaries/tests)."""
    directory = Path(directory)
    if not directory.exists():
        return []
    envelopes = [read_message(p) for p in sorted(directory.glob("*.json"))]
    return sorted(
        envelopes, key=lambda e: e.get("data", {}).get("transaction_id", "")
    )


def move_message(path: Path, dest_dir: Path) -> Path:
    """Move a message file into ``dest_dir`` (keeping its name). Returns new path."""
    path = Path(path)
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / path.name
    path.replace(target)
    return target
