"""agents.md and the AI-rule files encode the FinTech non-negotiables, and no
document accidentally contains a real PAN."""
import re


FINTECH_KEYWORDS = {
    "PAN handling": r"PAN",
    "idempotency": r"idempoten",
    "fail-safe decline": r"fail[- ]safe|decline",
    "audit-first": r"audit",
    "least privilege / 404": r"404|least privilege",
    "money rule": r"Decimal|minor unit|float",
}


def test_agents_md_covers_all_fintech_rules(agents_text):
    for label, pat in FINTECH_KEYWORDS.items():
        assert re.search(pat, agents_text, re.IGNORECASE), f"agents.md missing: {label}"


def test_agents_md_has_definition_of_done(agents_text):
    assert re.search(r"Definition of Done", agents_text, re.IGNORECASE)
    # DoD should be a checklist
    assert agents_text.count("- [ ]") >= 5


def test_copilot_rules_have_always_and_never(copilot_text):
    assert re.search(r"##\s*Always", copilot_text)
    assert re.search(r"##\s*Never", copilot_text)


def test_claude_rules_cover_core_defaults(claude_text):
    for label, pat in FINTECH_KEYWORDS.items():
        assert re.search(pat, claude_text, re.IGNORECASE), f"claude rules miss: {label}"


def test_no_real_pan_in_any_document(files):
    """No 13-19 consecutive digits (a PAN-shaped number) in any deliverable.

    The docs talk *about* PANs; they must never contain one. Year-like and
    short numbers (4217, 2026, 8601, 50, 400, 2000) are fine — those are < 13
    digits. This is the same scan the spec mandates for logs (T3 AC-d).
    """
    pan_like = re.compile(r"(?<!\d)\d{13,19}(?!\d)")
    for name, path in files.items():
        text = path.read_text(encoding="utf-8")
        hits = pan_like.findall(text)
        assert not hits, f"{name} contains PAN-shaped number(s): {hits}"


def test_money_never_float_stated_consistently(spec_text, agents_text, claude_text):
    for text, where in [(spec_text, "spec"), (agents_text, "agents"), (claude_text, "claude")]:
        assert re.search(r"never\s*`?float`?", text, re.IGNORECASE), \
            f"{where} does not forbid float money explicitly"
