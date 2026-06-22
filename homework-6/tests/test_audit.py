"""Unit tests for the audit trail (common.audit), incl. PII masking."""

from __future__ import annotations

import json

from common.audit import AuditLog, audit_event, mask_account


def test_mask_account_variants():
    assert mask_account("ACC-1001") == "ACC-****01"
    assert mask_account("12345678") == "****5678"
    assert mask_account("AB") == "****"          # too short, no dash
    assert mask_account("ACC-1") == "ACC-****"    # short body
    assert mask_account(None) == "<none>"
    assert mask_account("") == "<none>"


def test_audit_event_masks_accounts_and_timestamps():
    ev = audit_event(agent="validator", transaction_id="TXN001", outcome="validated",
                     source_account="ACC-1001", destination_account="ACC-2001")
    assert ev["source_account"] == "ACC-****01"
    assert ev["destination_account"] == "ACC-****01"
    assert ev["timestamp"].endswith("Z")
    assert ev["agent"] == "validator" and ev["outcome"] == "validated"


def test_audit_log_records_and_writes(tmp_path):
    log = AuditLog()
    log.record(agent="a", transaction_id="T1", outcome="ok")
    log.record(agent="b", transaction_id="T2", outcome="rejected", reason="bad")
    assert len(log.events) == 2
    path = log.write(tmp_path / "logs" / "audit.jsonl")
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[1])["reason"] == "bad"
