"""All required deliverables exist and are non-trivial."""


def test_all_deliverable_files_exist(files):
    for name, path in files.items():
        assert path.exists(), f"missing deliverable: {name} -> {path}"


def test_files_are_non_trivial(files):
    # Each deliverable should be substantive, not a stub.
    minimums = {
        "spec": 200,      # the main artifact, must be rich
        "agents": 60,
        "readme": 50,
        "copilot": 25,
        "claude": 25,
    }
    for name, path in files.items():
        lines = path.read_text(encoding="utf-8").splitlines()
        assert len(lines) >= minimums[name], (
            f"{name} too short: {len(lines)} < {minimums[name]} lines"
        )


def test_editor_rules_present_both_flavours(files):
    # Rubric: "one set of editor/AI rules" — we provide two, both must exist.
    assert files["copilot"].exists()
    assert files["claude"].exists()
