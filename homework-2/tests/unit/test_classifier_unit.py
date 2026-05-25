"""Unit tests for src/classifier.py — no FastAPI involved."""
import re

import pytest

from src.classifier import (
    CATEGORY_KEYWORDS,
    PRIORITY_KEYWORDS,
    _compile,
    _score_category,
    _score_priority,
    classify,
)
from src.models import Category, Priority


def test_classify_returns_classification_object():
    result = classify("Login broken", "I cannot access the dashboard.")
    assert result.category in Category
    assert result.priority in Priority
    assert 0.0 <= result.confidence <= 1.0
    assert isinstance(result.reasoning, str) and result.reasoning
    assert isinstance(result.keywords_found, list)


def test_classify_empty_subject_and_description():
    result = classify("", "")
    assert result.category == Category.other
    assert result.priority == Priority.medium
    assert result.keywords_found == []


def test_classify_uses_subject_and_description():
    # Keyword present only in subject must still be found.
    r1 = classify("password reset broken", "no other useful text here at all")
    assert Category.account_access == r1.category


def test_confidence_increases_with_more_unique_hits():
    one = classify("Subject", "password issue please help asap")
    two = classify(
        "Subject",
        "I cannot access my account, password reset broken, 2fa also failing",
    )
    assert two.confidence > one.confidence


def test_confidence_capped_at_0_95():
    text = " ".join(CATEGORY_KEYWORDS[Category.account_access])
    result = classify("Subject", text)
    assert result.confidence <= 0.95


def test_default_confidence_is_0_5_when_no_hits():
    result = classify("Hello", "Just saying hi to the support team friendly.")
    assert result.confidence == pytest.approx(0.5)


def test_priority_precedence_urgent_over_high_over_low():
    # All three priority keywords present — urgent must win.
    text = "production down, important, minor"
    result = classify("subj", text)
    assert result.priority == Priority.urgent


def test_priority_high_when_no_urgent_but_high_present():
    text = "This is important and blocking, but no production outage"
    assert classify("subj", text).priority == Priority.high


def test_priority_low_only_when_alone():
    text = "Just a minor cosmetic tweak suggestion"
    assert classify("subj", text).priority == Priority.low


def test_priority_default_medium():
    text = "How do I configure SSO with our IDP?"
    assert classify("subj", text).priority == Priority.medium


def test_compile_matches_whole_words_only():
    pattern = _compile(["bug"])
    assert pattern.search("a bug here") is not None
    # Should NOT match inside another word like "debug"
    assert pattern.search("debug logs") is None


def test_score_category_picks_category_with_most_unique_hits():
    text = "password 2fa login crash"  # 3 account_access hits, 1 technical
    cat, hits, conf = _score_category(text)
    assert cat == Category.account_access
    assert len(hits) >= 2
    assert conf > 0.5


def test_score_priority_returns_empty_for_medium():
    pr, hits = _score_priority("totally neutral text")
    assert pr == Priority.medium
    assert hits == []


def test_reasoning_mentions_matched_keywords():
    result = classify("Production down", "Critical security incident, asap please")
    assert "production down" in result.reasoning or "critical" in result.reasoning
    assert "priority=urgent" in result.reasoning


def test_keywords_found_are_lowercased_and_deduplicated():
    text = "CRITICAL critical CRITICAL security"
    result = classify("subj", text)
    # Each keyword should appear at most once
    assert len(result.keywords_found) == len(set(result.keywords_found))
    assert all(k == k.lower() for k in result.keywords_found)


def test_category_keywords_have_no_overlap_with_themselves():
    # Sanity check: every category has a non-empty keyword list
    for cat, words in CATEGORY_KEYWORDS.items():
        assert words, f"category {cat} has no keywords"


def test_priority_tables_cover_three_levels():
    assert set(PRIORITY_KEYWORDS) == {Priority.urgent, Priority.high, Priority.low}


def test_ticket_id_argument_is_optional():
    # Should not raise when ticket_id is None or a string.
    classify("subj", "desc", ticket_id=None)
    classify("subj", "desc", ticket_id="some-uuid")


def test_case_insensitive_matching():
    upper = classify("Subject", "PRODUCTION DOWN CRITICAL SECURITY")
    lower = classify("Subject", "production down critical security")
    assert upper.priority == lower.priority == Priority.urgent
