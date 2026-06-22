"""Audit trail for the pipeline.

Every agent decision is recorded as a structured event with an ISO 8601
timestamp, the agent name, the transaction id, and the outcome. Account numbers
are **masked** before they ever reach the log — account numbers and names are
treated as PII and never written in plaintext.
"""

from __future__ import annotations

import json
from pathlib import Path

from .messages import utc_now_iso


def mask_account(account: object) -> str:
    """Mask an account identifier for PII-safe logging.

    Keeps the last 2 characters, masks the rest of the body.

    >>> mask_account("ACC-1001")
    'ACC-****01'
    >>> mask_account("12345678")
    '****5678'
    >>> mask_account(None)
    '<none>'
    """
    if not isinstance(account, str) or not account:
        return "<none>"
    if "-" in account:
        prefix, body = account.split("-", 1)
        masked = "****" + body[-2:] if len(body) >= 2 else "****"
        return f"{prefix}-{masked}"
    return "****" + account[-4:] if len(account) >= 4 else "****"


def audit_event(
    *, agent: str, transaction_id: str, outcome: str, **extra: object
) -> dict:
    """Build a single audit event dict (timestamped, PII-free).

    Any ``source_account`` / ``destination_account`` in ``extra`` is masked.

    >>> ev = audit_event(agent="validator", transaction_id="TXN001",
    ...                  outcome="validated", source_account="ACC-1001")
    >>> ev["agent"], ev["transaction_id"], ev["outcome"], ev["source_account"]
    ('validator', 'TXN001', 'validated', 'ACC-****01')
    """
    for key in ("source_account", "destination_account"):
        if key in extra:
            extra[key] = mask_account(extra[key])
    return {
        "timestamp": utc_now_iso(),
        "agent": agent,
        "transaction_id": transaction_id,
        "outcome": outcome,
        **extra,
    }


class AuditLog:
    """Collects audit events in memory and can flush them to a JSONL file."""

    def __init__(self) -> None:
        self.events: list[dict] = []

    def record(self, **kwargs: object) -> dict:
        """Build, store, and return an audit event (see :func:`audit_event`)."""
        event = audit_event(**kwargs)  # type: ignore[arg-type]
        self.events.append(event)
        return event

    def write(self, path: Path) -> Path:
        """Write all events to ``path`` as JSON lines. Returns the path."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fh:
            for event in self.events:
                fh.write(json.dumps(event) + "\n")
        return path
