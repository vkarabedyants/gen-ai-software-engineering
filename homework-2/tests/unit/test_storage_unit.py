"""Unit tests for src/storage.py — direct TicketStore manipulation."""
from datetime import timedelta
from uuid import uuid4

import pytest

from src.models import (
    Category, Priority, Source, Status, Ticket, TicketMetadata,
)
from src.storage import TicketStore


def make(**overrides) -> Ticket:
    base = dict(
        customer_id="c1",
        customer_email="user@example.com",
        customer_name="Name",
        subject="Subject value",
        description="A description that is long enough.",
    )
    base.update(overrides)
    return Ticket(**base)


@pytest.fixture
def store() -> TicketStore:
    return TicketStore()


def test_empty_store(store):
    assert store.all() == []
    assert store.get(uuid4()) is None


def test_add_and_get(store):
    t = make()
    store.add(t)
    assert store.get(t.id) is t
    assert store.all() == [t]


def test_add_returns_same_object(store):
    t = make()
    assert store.add(t) is t


def test_delete_returns_true_when_present(store):
    t = store.add(make())
    assert store.delete(t.id) is True
    assert store.get(t.id) is None


def test_delete_returns_false_when_missing(store):
    assert store.delete(uuid4()) is False


def test_update_refreshes_updated_at(store):
    import time
    t = store.add(make())
    original = t.updated_at
    time.sleep(0.001)
    t.subject = "Changed subject value"
    store.update(t)
    assert t.updated_at > original


def test_filter_no_filters_returns_all(store):
    a, b = make(), make(customer_id="c2")
    store.add(a)
    store.add(b)
    ids = {t.id for t in store.filter()}
    assert ids == {a.id, b.id}


def test_filter_by_category(store):
    a = store.add(make(category=Category.billing_question))
    store.add(make(category=Category.bug_report))
    assert store.filter(category=Category.billing_question) == [a]


def test_filter_by_priority(store):
    a = store.add(make(priority=Priority.urgent))
    store.add(make(priority=Priority.low))
    assert store.filter(priority=Priority.urgent) == [a]


def test_filter_by_status(store):
    a = store.add(make(status=Status.resolved))
    store.add(make(status=Status.new))
    assert store.filter(status=Status.resolved) == [a]


def test_filter_by_customer_id(store):
    a = store.add(make(customer_id="VIP"))
    store.add(make(customer_id="other"))
    assert store.filter(customer_id="VIP") == [a]


def test_filter_by_assigned_to(store):
    a = store.add(make(assigned_to="agent-1"))
    store.add(make(assigned_to=None))
    assert store.filter(assigned_to="agent-1") == [a]


def test_filter_combined(store):
    target = store.add(make(
        category=Category.billing_question,
        priority=Priority.urgent,
        customer_id="VIP",
    ))
    store.add(make(category=Category.billing_question, priority=Priority.low, customer_id="VIP"))
    store.add(make(category=Category.billing_question, priority=Priority.urgent, customer_id="other"))
    result = store.filter(
        category=Category.billing_question,
        priority=Priority.urgent,
        customer_id="VIP",
    )
    assert result == [target]


def test_reset_clears_everything(store):
    for _ in range(5):
        store.add(make())
    assert len(store.all()) == 5
    store.reset()
    assert store.all() == []


def test_filter_returns_independent_list(store):
    store.add(make())
    a = store.all()
    a.clear()
    # Mutating the returned list must not empty the store
    assert len(store.all()) == 1


def test_filter_unknown_category_returns_empty(store):
    store.add(make(category=Category.bug_report))
    assert store.filter(category=Category.account_access) == []
