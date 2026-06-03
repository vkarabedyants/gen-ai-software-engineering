"""Task 2 — auto-classification (10 tests)."""
import pytest

from src.classifier import classify
from src.models import Category, Priority

from .conftest import make_ticket_payload


@pytest.mark.parametrize("text,expected_category", [
    ("Can't access my account, password reset broken", Category.account_access),
    ("App crashes with 500 error on every request", Category.technical_issue),
    ("There is a duplicate charge on my invoice", Category.billing_question),
    ("Feature request: please add dark mode to the dashboard", Category.feature_request),
    ("Bug: steps to reproduce — login twice, settings lost", Category.bug_report),
])
def test_classify_categories(text, expected_category):
    result = classify("Subject", text)
    assert result.category == expected_category


def test_classify_other_fallback():
    result = classify("Quick question", "Just a friendly hello and a thank-you note.")
    assert result.category == Category.other


@pytest.mark.parametrize("text,expected_priority", [
    ("Production down right now, critical security issue!", Priority.urgent),
    ("Important and blocking, please help asap", Priority.high),
    ("Just a minor cosmetic suggestion", Priority.low),
    ("How do I configure SSO?", Priority.medium),
])
def test_classify_priorities(text, expected_priority):
    assert classify("Subject", text).priority == expected_priority


def test_endpoint_auto_classify(client):
    created = client.post("/tickets", json=make_ticket_payload(
        subject="Critical: production down",
        description="Production down — login broken for all users, this is urgent for us.",
    )).json()
    r = client.post(f"/tickets/{created['id']}/auto-classify")
    assert r.status_code == 200
    body = r.json()
    cls = body["classification"]
    assert cls is not None
    assert cls["priority"] == "urgent"
    assert cls["category"] == "account_access"
    assert 0.0 <= cls["confidence"] <= 1.0
    assert isinstance(cls["keywords_found"], list)
    assert "reasoning" in cls and cls["reasoning"]


def test_auto_classify_on_create_flag(client):
    r = client.post(
        "/tickets",
        params={"auto_classify": "true"},
        json=make_ticket_payload(
            subject="Login broken", description="Password reset link is broken, blocking me.",
        ),
    )
    assert r.status_code == 201
    body = r.json()
    assert body["classification"] is not None
    assert body["category"] == "account_access"


def test_manual_override_preserved(client):
    created = client.post("/tickets", json=make_ticket_payload(
        category="other", priority="low",
    )).json()
    r = client.post(f"/tickets/{created['id']}/auto-classify")
    body = r.json()
    # Without override flag, the manually-set category stays
    assert body["category"] == "other"
    # Classification still recorded
    assert body["classification"] is not None


def test_override_flag_replaces_category(client):
    created = client.post("/tickets", json=make_ticket_payload(
        category="other", priority="low",
        subject="Production down", description="Critical security incident, urgent for us.",
    )).json()
    r = client.post(f"/tickets/{created['id']}/auto-classify", params={"override": "true"})
    body = r.json()
    assert body["priority"] == "urgent"
