"""Single source of test fixtures for ticket payloads.

Tests should reuse these instead of redefining locally so payload changes
ripple through every test in one place.
"""
from __future__ import annotations

from typing import Any, Dict

from src.models import Ticket


def ticket_payload(**overrides: Any) -> Dict[str, Any]:
    """Valid JSON-body for POST /tickets. Override any field by kwarg."""
    base: Dict[str, Any] = {
        "customer_id": "cust-001",
        "customer_email": "alice@example.com",
        "customer_name": "Alice",
        "subject": "Login broken after password reset",
        "description": "I cannot access my account since this morning, please help asap.",
    }
    base.update(overrides)
    return base


def make_ticket(**overrides: Any) -> Ticket:
    """Stored-shape Ticket; reuses ticket_payload() defaults."""
    return Ticket(**ticket_payload(**overrides))
