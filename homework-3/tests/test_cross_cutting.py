"""Cross-cutting rubric requirements must live in the spec, not only the README:
edge cases, verification, and performance — each as a first-class part."""
import re


# ---------- Edge cases (§10) ----------

def test_edge_case_table_has_many_rows(spec_text):
    ec_ids = re.findall(r"\|\s*(EC-\d+)\s*\|", spec_text)
    assert len(set(ec_ids)) >= 15, f"only {len(set(ec_ids))} edge cases"


def test_edge_cases_numbered_contiguously(spec_text):
    ec_nums = sorted(int(x.split("-")[1]) for x in set(re.findall(r"EC-\d+", spec_text)))
    assert ec_nums == list(range(1, ec_nums[-1] + 1)), f"gaps in EC ids: {ec_nums}"


def test_edge_case_table_has_compliance_column(spec_text):
    # The rubric wants expected behavior + audit/compliance implication.
    ec_section = spec_text.split("## 10.")[1].split("## 11.")[0]
    # Find the markdown table header row (the one starting with "| ID |").
    header = next(
        (ln for ln in ec_section.splitlines() if ln.strip().startswith("| ID")),
        "",
    )
    assert header, "no edge-case table header row found"
    assert "Expected behavior" in header, header
    assert "implication" in header.lower(), header


def test_key_edge_cases_present(spec_text):
    # Specific failure modes the rubric hints at must be covered.
    must_cover = [
        "already frozen",          # idempotent no-op
        "concurrent",              # concurrency
        "ceiling",                 # invalid limit
        "unreachable",             # partial failure / fail-safe
        "pending",                 # replace with pending auths
        "another user",            # permission boundary
    ]
    low = spec_text.lower()
    for phrase in must_cover:
        assert phrase.lower() in low, f"edge cases miss: {phrase!r}"


# ---------- Verification (§9) ----------

def test_verification_matrix_covers_every_objective(spec_text):
    ver = spec_text.split("## 9.")[1].split("## 10.")[0]
    for i in range(1, 8):
        assert f"MO-{i}" in ver, f"verification matrix omits MO-{i}"


def test_verification_lists_test_categories(spec_text):
    ver = spec_text.split("## 9.")[1].split("## 10.")[0].lower()
    assert "unit" in ver
    assert "integration" in ver or "e2e" in ver
    assert "fixture" in ver or "reconcil" in ver


def test_reconciliation_check_present(spec_text):
    assert re.search(r"reconcil", spec_text, re.IGNORECASE)
    # count drift between issued cards and audit events
    assert "card.issued" in spec_text


# ---------- Performance (§4) ----------

def test_performance_targets_use_percentiles(spec_text):
    perf = spec_text.split("### Performance")[1].split("### Security")[0]
    assert re.search(r"p99", perf), "no p99 latency budget"
    assert re.search(r"p50", perf), "no p50 latency budget"
    assert re.search(r"\bms\b", perf), "no millisecond budget"


def test_throughput_target_present(spec_text):
    assert re.search(r"\d[\d,]*\s*(authorize\s+)?decisions?/sec", spec_text)


def test_assumed_targets_are_labelled(spec_text):
    # Hypothetical numbers must be flagged, per rubric.
    assert spec_text.lower().count("assumed target") >= 2


def test_pagination_rule_is_cursor_based(spec_text):
    assert re.search(r"cursor", spec_text, re.IGNORECASE)
    assert re.search(r"not offset|not\s*\(offset\)|cursor-based \(not offset\)",
                     spec_text, re.IGNORECASE)
