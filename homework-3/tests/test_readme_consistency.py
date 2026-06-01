"""README must summarise, justify, and map best practices to file/section refs."""
import re


def test_readme_references_all_other_deliverables(readme_text):
    for ref in ["specification.md", "agents.md",
                "copilot-instructions.md", "rules.md"]:
        assert ref in readme_text, f"README does not link {ref}"


def test_readme_has_required_sections(readme_text):
    low = readme_text.lower()
    assert "task summary" in low or "summary" in low
    assert "rationale" in low
    assert "best practice" in low


def test_readme_justifies_performance_targets(readme_text):
    # Rubric: explain how performance targets were chosen.
    low = readme_text.lower()
    assert "assumed" in low
    assert re.search(r"p99|latency|50\s*ms", low), "no perf rationale in README"


def test_best_practice_map_points_into_spec(readme_text):
    # The best-practices table should cite spec IDs (NFR-/MO-/EC-/§).
    assert re.search(r"NFR-\d+", readme_text)
    assert re.search(r"(MO-\d+|EC-\d+)", readme_text)


def test_readme_declares_no_code(readme_text):
    assert re.search(r"no code|specification only|no implementation",
                     readme_text, re.IGNORECASE)


def test_readme_states_author_and_tools(readme_text):
    low = readme_text.lower()
    assert "student" in low or "victor" in low
    assert "claude code" in low
