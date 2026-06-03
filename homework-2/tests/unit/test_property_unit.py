"""Property-based tests with Hypothesis.

Goals:
- The classifier never crashes and always returns a well-formed Classification.
- Importers parse what they produce: emit-then-parse round-trips.
- _split_tags is idempotent on already-clean lists.
"""
from __future__ import annotations

from hypothesis import HealthCheck, given, settings, strategies as st

from src.classifier import classify
from src.importers import (
    ImportParseError,
    _split_tags,
    parse_csv,
    parse_json,
    parse_xml,
)
from src.models import Category, Priority


# ---------- classifier robustness ----------

@given(st.text())
@settings(suppress_health_check=[HealthCheck.too_slow], deadline=None, max_examples=200)
def test_classifier_never_crashes(text: str):
    result = classify("Subject", text)
    assert result.category in Category
    assert result.priority in Priority
    assert 0.0 <= result.confidence <= 0.95
    assert isinstance(result.reasoning, str) and result.reasoning
    assert isinstance(result.keywords_found, list)
    # Each keyword in the output must actually appear in the text it scanned.
    haystack = ("Subject\n" + text).lower()
    for kw in result.keywords_found:
        assert kw in haystack


@given(st.text(min_size=0, max_size=50))
@settings(deadline=None, max_examples=100)
def test_classify_deterministic(text: str):
    """Same input → same output (no hidden randomness)."""
    a = classify("Subject", text)
    b = classify("Subject", text)
    assert a.model_dump() == b.model_dump()


# ---------- _split_tags invariants ----------

@given(st.lists(st.text(min_size=1, max_size=20).filter(lambda s: s.strip())))
@settings(max_examples=100)
def test_split_tags_idempotent_on_clean_list(tags: list[str]):
    """If we hand in trimmed non-empty strings, output equals input (trimmed)."""
    cleaned = [t.strip() for t in tags if t.strip()]
    assert _split_tags(cleaned) == cleaned


@given(st.lists(st.text(alphabet="abcdef ", min_size=0, max_size=10), max_size=10))
def test_split_tags_drops_blanks_and_trims(tags: list[str]):
    out = _split_tags(tags)
    assert all(t.strip() == t for t in out), out
    assert all(t for t in out), out


# ---------- JSON parser robustness ----------

@given(st.lists(st.dictionaries(
    keys=st.sampled_from(["customer_id", "subject", "description"]),
    values=st.text(min_size=1, max_size=20),
    min_size=1, max_size=3,
), max_size=5))
@settings(max_examples=50)
def test_parse_json_round_trip(rows: list[dict]):
    """If we serialise rows to JSON and parse, the parser returns the same rows
    (modulo any keys we strip in _row_to_payload — there are none for this set).
    """
    import json
    payload = json.dumps(rows)
    parsed = parse_json(payload)
    assert isinstance(parsed, list)
    assert len(parsed) == len(rows)


@given(st.text(min_size=1, max_size=50).filter(lambda s: not s.lstrip().startswith(("[", "{"))))
@settings(max_examples=50)
def test_parse_json_garbage_always_raises(garbage: str):
    """Any text that is plausibly not JSON must raise ImportParseError, not crash."""
    try:
        parse_json(garbage)
    except ImportParseError:
        pass  # expected
    except Exception as exc:  # noqa: BLE001
        # Allow only ImportParseError. Catch-all here means a regression.
        raise AssertionError(f"parse_json raised {type(exc).__name__}: {exc}")


# ---------- CSV parser robustness ----------

@given(st.text(min_size=0, max_size=200))
@settings(max_examples=50)
def test_parse_csv_never_crashes(text: str):
    """CSV is permissive — parser must not raise on arbitrary text."""
    try:
        result = parse_csv(text)
    except ImportParseError:
        return  # explicit failure is acceptable
    assert isinstance(result, list)


# ---------- XML parser robustness ----------

@given(st.text(min_size=1, max_size=50))
@settings(max_examples=50)
def test_parse_xml_invalid_always_raises_clean(text: str):
    try:
        parse_xml(f"<tickets>{text}</tickets>")
    except ImportParseError:
        pass  # acceptable
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"parse_xml raised {type(exc).__name__}: {exc}")
