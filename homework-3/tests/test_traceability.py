"""Traceability: goal -> objective -> task -> acceptance, in both directions."""
import re


def _defined_ids(text: str, prefix: str) -> set[str]:
    # IDs are *defined* in a bolded list item like "**MO-1 —" or "**NFR-3 —"
    return set(re.findall(rf"\*\*({prefix}-\d+)\s*[—-]", text))


def test_seven_mid_level_objectives_defined(spec_text):
    mos = _defined_ids(spec_text, "MO")
    assert mos == {f"MO-{i}" for i in range(1, 8)}, mos


def test_every_objective_referenced_by_a_task(tasks):
    referenced: set[str] = set()
    for tid, block in tasks.items():
        serves = re.search(r"\*\*Serves:\*\*(.+)", block)
        assert serves, f"{tid} has no **Serves:** line"
        referenced |= set(re.findall(r"MO-\d+", serves.group(1)))
    for i in range(1, 8):
        assert f"MO-{i}" in referenced, f"MO-{i} not served by any task"


def test_every_task_has_serves_and_acceptance(tasks):
    assert len(tasks) >= 10, f"expected a substantial task list, got {len(tasks)}"
    for tid, block in tasks.items():
        assert "**Serves:**" in block, f"{tid} missing Serves"
        assert "**AC:**" in block, f"{tid} missing Acceptance Criteria"
        # Each task should name a file to create/update and a function
        assert "**Create/Update:**" in block, f"{tid} missing Create/Update"


def test_no_task_references_undefined_objective(tasks, spec_text):
    defined = _defined_ids(spec_text, "MO")
    for tid, block in tasks.items():
        serves = re.search(r"\*\*Serves:\*\*(.+)", block).group(1)
        for mo in re.findall(r"MO-\d+", serves):
            assert mo in defined, f"{tid} serves undefined {mo}"


def test_acceptance_criteria_are_checkable(tasks):
    # Each AC block should have at least two lettered/:checkable: items (a)/(b)
    for tid, block in tasks.items():
        ac_part = block.split("**AC:**", 1)[1]
        letters = re.findall(r"^\s*-\s*\(([a-z])\)", ac_part, re.MULTILINE)
        assert len(letters) >= 2, f"{tid} has <2 checkable AC items: {letters}"


def test_nfr_ids_defined_1_to_13(spec_text):
    nfrs = _defined_ids(spec_text, "NFR")
    assert nfrs == {f"NFR-{i}" for i in range(1, 14)}, nfrs


def test_critical_nfrs_referenced_outside_definition(spec_text):
    # PAN(6), audit(9), idempotency(10), fail-safe(11), money(12) must be used,
    # not just defined — each should appear at least twice in the spec.
    for n in (6, 9, 10, 11, 12):
        count = len(re.findall(rf"NFR-{n}\b", spec_text))
        assert count >= 2, f"NFR-{n} only appears {count}x (defined but unused)"
