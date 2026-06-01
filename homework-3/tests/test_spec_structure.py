"""specification.md contains every required layer from the rubric table."""
import re


REQUIRED_SECTIONS = [
    r"##\s*1\.\s*High-Level Objective",
    r"##\s*2\.\s*Stakeholders",
    r"##\s*3\.\s*Mid-Level Objectives",
    r"##\s*4\.\s*Non-Functional",
    r"##\s*5\.\s*Implementation Notes",
    r"##\s*6\.\s*Card State Machine",
    r"##\s*7\.\s*Context",
    r"##\s*8\.\s*Low-Level Tasks",
    r"##\s*9\.\s*Verification",
    r"##\s*10\.\s*Edge Cases",
]


def test_all_required_sections_present(spec_text):
    for pat in REQUIRED_SECTIONS:
        assert re.search(pat, spec_text), f"missing section: {pat}"


def test_high_level_objective_has_scope_boundary_one_sentence(spec_text):
    assert "Scope boundary (one sentence)" in spec_text


def test_context_has_beginning_and_ending(spec_text):
    assert re.search(r"###\s*Beginning context", spec_text)
    assert re.search(r"###\s*Ending context", spec_text)


def test_state_machine_has_transition_table_and_terminal(spec_text):
    # §6 must show a transition allow-list and mark `closed` terminal
    assert "invalid_transition" in spec_text
    assert re.search(r"closed.*TERMINAL", spec_text, re.IGNORECASE | re.DOTALL)


def test_implementation_notes_cover_money_idempotency_pan(spec_text):
    notes = spec_text.split("## 5.")[1].split("## 6.")[0]
    assert "never `float`" in notes or "never float" in notes.lower()
    assert "idempoten" in notes.lower()
    assert "PAN" in notes
    assert "audit" in notes.lower()
