"""Exact math + logging assertions for the classifier."""
import logging

import pytest

from src.classifier import classify
from src.models import Category, Priority


# Exact confidence per the formula: 0.5 + 0.15*unique_hits, capped 0.95.

def test_confidence_zero_hits_is_exactly_0_5():
    result = classify("Greetings", "Just saying hello to the support team friends.")
    assert result.confidence == pytest.approx(0.5)
    assert result.category == Category.other


def test_confidence_one_hit_is_exactly_0_65():
    # Single account_access keyword: 'password'
    result = classify("subj", "I forgot my password and need help reading docs.")
    assert result.confidence == pytest.approx(0.65)


def test_confidence_two_hits_is_exactly_0_80():
    # Two distinct account_access keywords: 'password' and 'login'
    result = classify("subj", "Cannot login after password change yesterday afternoon.")
    # 'cannot' won't match; "cannot access" requires the phrase. 'login' + 'password'
    assert result.confidence == pytest.approx(0.80)
    assert {"login", "password"}.issubset(set(result.keywords_found))


def test_confidence_three_or_more_hits_caps_at_0_95():
    # Pack as many distinct keywords as possible
    text = "cannot access my account, password reset broken, 2fa locked out, account locked"
    result = classify("subj", text)
    assert result.confidence == pytest.approx(0.95)


def test_priority_urgent_overrides_high_and_low():
    text = "Production down, important and blocking, but only minor visual issue"
    result = classify("subj", text)
    assert result.priority == Priority.urgent


def test_priority_high_when_urgent_absent():
    result = classify("subj", "Important and blocking, plus a minor visual thing.")
    assert result.priority == Priority.high


def test_priority_low_when_only_low_keywords():
    result = classify("subj", "Just a small cosmetic suggestion if you have time.")
    assert result.priority == Priority.low


def test_keywords_found_lowercased_and_unique():
    text = "PASSWORD reset, password again, PASSWORD third time"
    result = classify("subj", text)
    assert result.keywords_found.count("password") == 1
    assert all(kw == kw.lower() for kw in result.keywords_found)


def test_reasoning_contains_category_and_priority_explanation():
    # Use text with at least one category keyword so the reasoning explicitly mentions category=
    result = classify(
        "Production down",
        "Critical security incident, password reset broken, urgent for us!",
    )
    r = result.reasoning
    assert "category=" in r
    assert "priority=" in r


def test_reasoning_explains_category_fallback():
    # No category keywords — should say so explicitly
    result = classify("Subject", "Quick question please if you can help out here.")
    assert "defaulted to 'other'" in result.reasoning


# Logging

def test_classifier_logs_one_info_per_classification(caplog):
    caplog.set_level(logging.INFO, logger="classifier")
    classify("subj", "production down security critical", ticket_id="tx-1")
    records = [r for r in caplog.records if r.name == "classifier"]
    assert len(records) == 1
    assert records[0].levelno == logging.INFO
    assert "tx-1" in records[0].getMessage()


def test_classifier_log_includes_decision_fields(caplog):
    caplog.set_level(logging.INFO, logger="classifier")
    classify("subj", "production down critical", ticket_id="tx-X")
    msg = caplog.records[-1].getMessage()
    # human-readable, must mention category, priority, confidence
    assert "category=" in msg
    assert "priority=" in msg
    assert "confidence=" in msg
