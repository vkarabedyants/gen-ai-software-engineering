"""Keyword-based auto-classification for tickets.

Returns category, priority, confidence, reasoning, and keywords_found.
"""
from __future__ import annotations

import logging
import re
from typing import Iterable, List, Tuple

from .models import Category, Classification, Priority

log = logging.getLogger("classifier")


# Each category maps to a list of keyword/phrase patterns. Patterns are
# matched case-insensitively as whole words/phrases.
CATEGORY_KEYWORDS: dict[Category, List[str]] = {
    Category.account_access: [
        "login", "log in", "sign in", "password", "reset password",
        "2fa", "two-factor", "two factor", "mfa", "locked out", "can't access",
        "cant access", "cannot access", "access denied", "account locked",
    ],
    Category.technical_issue: [
        "error", "crash", "crashed", "crashing", "exception", "stack trace",
        "500", "503", "timeout", "slow", "broken", "not working", "fails",
    ],
    Category.billing_question: [
        "invoice", "payment", "refund", "charge", "billing", "subscription",
        "credit card", "receipt", "pricing", "discount",
    ],
    Category.feature_request: [
        "feature request", "would like", "could you add", "please add",
        "enhancement", "suggestion", "improvement", "wish",
    ],
    Category.bug_report: [
        "bug", "defect", "repro", "reproduction", "steps to reproduce",
        "expected behavior", "actual behavior", "screenshot attached",
    ],
}


PRIORITY_KEYWORDS: dict[Priority, List[str]] = {
    Priority.urgent: [
        "can't access", "cant access", "cannot access", "critical",
        "production down", "prod down", "security",
    ],
    Priority.high: ["important", "blocking", "asap", "urgent for us"],
    Priority.low: ["minor", "cosmetic", "suggestion", "nice to have"],
}


def _compile(words: Iterable[str]) -> re.Pattern[str]:
    escaped = sorted({re.escape(w) for w in words}, key=len, reverse=True)
    return re.compile(r"(?<![a-z0-9])(" + "|".join(escaped) + r")(?![a-z0-9])", re.IGNORECASE)


_CATEGORY_PATTERNS = {cat: _compile(kw) for cat, kw in CATEGORY_KEYWORDS.items()}
_PRIORITY_PATTERNS = {pr: _compile(kw) for pr, kw in PRIORITY_KEYWORDS.items()}


def _score_category(text: str) -> Tuple[Category, List[str], float]:
    best_cat = Category.other
    best_hits: List[str] = []
    best_unique = 0
    for cat, pattern in _CATEGORY_PATTERNS.items():
        hits = pattern.findall(text)
        unique = len({h.lower() for h in hits})
        if unique > best_unique:
            best_unique = unique
            best_cat = cat
            best_hits = sorted({h.lower() for h in hits})
    confidence = 0.5 if best_unique == 0 else min(0.5 + 0.15 * best_unique, 0.95)
    return best_cat, best_hits, confidence


def _score_priority(text: str) -> Tuple[Priority, List[str]]:
    # Urgent > High > Low; default Medium.
    for pr in (Priority.urgent, Priority.high, Priority.low):
        pattern = _PRIORITY_PATTERNS[pr]
        hits = pattern.findall(text)
        if hits:
            return pr, sorted({h.lower() for h in hits})
    return Priority.medium, []


def classify(subject: str, description: str, *, ticket_id: str | None = None) -> Classification:
    text = f"{subject}\n{description}"
    category, cat_hits, confidence = _score_category(text)
    priority, pri_hits = _score_priority(text)
    keywords = sorted(set(cat_hits) | set(pri_hits))

    reason_parts = []
    if cat_hits:
        reason_parts.append(
            f"category={category.value} matched keywords: {', '.join(cat_hits)}"
        )
    else:
        reason_parts.append("no category keywords matched; defaulted to 'other'")
    if pri_hits:
        reason_parts.append(
            f"priority={priority.value} matched: {', '.join(pri_hits)}"
        )
    else:
        reason_parts.append("priority defaulted to 'medium'")
    reasoning = "; ".join(reason_parts)

    result = Classification(
        category=category,
        priority=priority,
        confidence=round(confidence, 2),
        reasoning=reasoning,
        keywords_found=keywords,
    )
    log.info(
        "classified ticket=%s category=%s priority=%s confidence=%.2f",
        ticket_id, result.category.value, result.priority.value, result.confidence,
    )
    return result
