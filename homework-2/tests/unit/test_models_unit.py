"""Unit tests for src/models.py — Pydantic model behaviour without the API."""
from datetime import datetime
from uuid import UUID

import pytest
from pydantic import ValidationError

from src.models import (
    Category,
    Classification,
    Priority,
    Source,
    Status,
    Ticket,
    TicketCreate,
    TicketMetadata,
    TicketUpdate,
)


def _valid_create_kwargs(**overrides):
    base = dict(
        customer_id="c1",
        customer_email="user@example.com",
        customer_name="User",
        subject="Subject value",
        description="A description that is long enough to pass.",
    )
    base.update(overrides)
    return base


# ---------- defaults ----------

def test_ticket_create_defaults():
    t = TicketCreate(**_valid_create_kwargs())
    assert t.status == Status.new
    assert t.category is None
    assert t.priority is None
    assert t.tags == []
    assert isinstance(t.metadata, TicketMetadata)
    assert t.metadata.source == Source.api


def test_ticket_has_uuid_and_timestamps():
    t = Ticket(**_valid_create_kwargs())
    assert isinstance(t.id, UUID)
    assert isinstance(t.created_at, datetime)
    assert isinstance(t.updated_at, datetime)
    assert t.resolved_at is None


# ---------- tag normalisation ----------

def test_tags_trimmed_and_blanks_dropped():
    t = TicketCreate(**_valid_create_kwargs(tags=["  vip  ", "", "trial", "  "]))
    assert t.tags == ["vip", "trial"]


def test_tags_default_empty_list():
    t = TicketCreate(**_valid_create_kwargs())
    assert t.tags == []


# ---------- field length & format ----------

def test_subject_min_length():
    with pytest.raises(ValidationError):
        TicketCreate(**_valid_create_kwargs(subject=""))


def test_subject_max_length():
    with pytest.raises(ValidationError):
        TicketCreate(**_valid_create_kwargs(subject="x" * 201))


def test_description_min_length():
    with pytest.raises(ValidationError):
        TicketCreate(**_valid_create_kwargs(description="short"))


def test_description_max_length():
    with pytest.raises(ValidationError):
        TicketCreate(**_valid_create_kwargs(description="x" * 2001))


def test_customer_id_min_length():
    with pytest.raises(ValidationError):
        TicketCreate(**_valid_create_kwargs(customer_id=""))


def test_invalid_email():
    with pytest.raises(ValidationError):
        TicketCreate(**_valid_create_kwargs(customer_email="not-an-email"))


# ---------- enum validation ----------

@pytest.mark.parametrize("field,value", [
    ("category", "made_up"),
    ("priority", "super-urgent"),
    ("status", "archived"),
])
def test_invalid_enum_values(field, value):
    with pytest.raises(ValidationError):
        TicketCreate(**_valid_create_kwargs(**{field: value}))


# ---------- extra fields ----------

def test_extra_fields_rejected():
    with pytest.raises(ValidationError):
        TicketCreate(**_valid_create_kwargs(foo="bar"))


def test_metadata_extra_fields_rejected():
    with pytest.raises(ValidationError):
        TicketCreate(**_valid_create_kwargs(metadata={"source": "api", "extra": "no"}))


# ---------- TicketUpdate ----------

def test_ticket_update_all_optional():
    # Empty update is valid (no fields required)
    upd = TicketUpdate()
    assert upd.model_dump(exclude_unset=True) == {}


def test_ticket_update_partial_subset():
    upd = TicketUpdate(status=Status.in_progress, assigned_to="agent-42")
    dumped = upd.model_dump(exclude_unset=True)
    assert dumped == {"status": Status.in_progress, "assigned_to": "agent-42"}


def test_ticket_update_validates_enums():
    with pytest.raises(ValidationError):
        TicketUpdate(status="archived")


# ---------- Classification ----------

def test_classification_confidence_bounds():
    Classification(category=Category.other, priority=Priority.medium,
                   confidence=0.0, reasoning="r", keywords_found=[])
    Classification(category=Category.other, priority=Priority.medium,
                   confidence=1.0, reasoning="r", keywords_found=[])


def test_classification_confidence_out_of_range():
    with pytest.raises(ValidationError):
        Classification(category=Category.other, priority=Priority.medium,
                       confidence=1.5, reasoning="r", keywords_found=[])
    with pytest.raises(ValidationError):
        Classification(category=Category.other, priority=Priority.medium,
                       confidence=-0.1, reasoning="r", keywords_found=[])


# ---------- TicketMetadata ----------

def test_metadata_defaults():
    md = TicketMetadata()
    assert md.source == Source.api
    assert md.browser is None
    assert md.device_type is None


def test_metadata_accepts_all_sources():
    for src in Source:
        TicketMetadata(source=src)
