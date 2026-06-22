"""End-to-end integration test for the full pipeline.

Runs the integrator against the shipped sample into an isolated ``tmp_path``
shared tree (never the real ``shared/``), and asserts the documented outcomes.
"""

from __future__ import annotations

import json

from integrator import SAMPLE, build_summary, result_envelopes, run_pipeline, summary_text


def test_full_pipeline_processes_all_transactions(tmp_path):
    summary = run_pipeline(sample_path=SAMPLE, base=tmp_path / "shared")

    # every sample transaction reaches results
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    assert summary["total"] == len(sample) == 8

    envelopes = result_envelopes(tmp_path / "shared")
    result_ids = {e["data"]["transaction_id"] for e in envelopes}
    assert result_ids == {t["transaction_id"] for t in sample}


def test_expected_outcomes(tmp_path):
    summary = run_pipeline(sample_path=SAMPLE, base=tmp_path / "shared")
    assert summary["by_status"] == {"settled": 6, "rejected": 1, "held_for_review": 1}

    rejected = {r["transaction_id"] for r in summary["rejected"]}
    held = {h["transaction_id"] for h in summary["held"]}
    assert rejected == {"TXN006"}          # invalid currency XYZ
    assert held == {"TXN005"}              # $75k wire, risk 60
    assert summary["total_settled_net"] == "40074.99"


def test_audit_log_written(tmp_path):
    run_pipeline(sample_path=SAMPLE, base=tmp_path / "shared")
    audit = (tmp_path / "shared" / "results" / "audit-log.jsonl")
    assert audit.exists()
    events = [json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
    # validator runs for all 8; rejected stop there; others continue
    assert sum(1 for e in events if e["agent"] == "transaction_validator") == 8
    # PII never leaks: no raw account number in the audit log
    assert "ACC-1001" not in audit.read_text(encoding="utf-8")


def test_summary_artifacts_written(tmp_path):
    run_pipeline(sample_path=SAMPLE, base=tmp_path / "shared")
    results = tmp_path / "shared" / "results"
    assert (results / "pipeline-summary.json").exists()
    text = (results / "pipeline-summary.txt").read_text(encoding="utf-8")
    assert "Banking Pipeline Summary" in text


def test_setup_shared_clears_previous_run(tmp_path):
    base = tmp_path / "shared"
    run_pipeline(sample_path=SAMPLE, base=base)
    first = len(result_envelopes(base))
    run_pipeline(sample_path=SAMPLE, base=base)  # re-run must not duplicate
    assert len(result_envelopes(base)) == first


def test_summary_text_renders(tmp_path):
    summary = run_pipeline(sample_path=SAMPLE, base=tmp_path / "shared")
    text = summary_text(summary)
    assert "rejected" in text.lower() and "TXN006" in text
