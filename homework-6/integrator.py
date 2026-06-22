"""Integrator / orchestrator for the multi-agent banking pipeline.

Loads ``sample-transactions.json``, wraps each record in a message envelope, and
drives it through the three agents in order, physically moving the message file
through the shared directories at each step:

    input ──validator──▶ output ──fraud_detector──▶ output ──settlement──▶ results
                │ (rejected)
                └──────────────────────────────────────────────────────▶ results

The run is deterministic and sequential (one transaction fully traverses the
pipeline before the next), which keeps it reproducible and easy to test. Every
agent decision is appended to an audit log, and a human-readable + JSON summary
are written to ``shared/results/``.

Run it::

    python integrator.py
"""

from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agents import fraud_detector, settlement_processor, transaction_validator
from common.audit import AuditLog
from common.messages import make_envelope, move_message, read_messages, write_message

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "sample-transactions.json"
SHARED = ROOT / "shared"
STAGES = ("input", "processing", "output", "results")


def setup_shared(base: Path = SHARED) -> dict[str, Path]:
    """(Re)create empty shared directories. Returns a name→path mapping."""
    dirs = {}
    for name in STAGES:
        d = base / name
        d.mkdir(parents=True, exist_ok=True)
        for f in d.glob("*.json"):
            f.unlink()
        dirs[name] = d
    # also clear stray summary/audit artifacts from a prior run
    for stale in ("pipeline-summary.txt", "pipeline-summary.json", "audit-log.jsonl"):
        p = base / "results" / stale
        if p.exists():
            p.unlink()
    return dirs


def _hand_to(path: Path, dest_dir: Path, envelope: dict) -> Path:
    """Move a message file to ``dest_dir`` and rewrite it with ``envelope``."""
    new_path = move_message(path, dest_dir)
    new_path.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
    return new_path


def run_pipeline(sample_path: Path = SAMPLE, base: Path = SHARED) -> dict:
    """Run the full pipeline and return a summary dict."""
    dirs = setup_shared(base)
    audit = AuditLog()
    transactions = json.loads(Path(sample_path).read_text(encoding="utf-8"))

    for txn in transactions:
        txn_id = txn.get("transaction_id", "?")
        env = make_envelope(
            source_agent="integrator",
            target_agent=transaction_validator.AGENT_NAME,
            message_type="transaction",
            data=dict(txn),
        )
        path = write_message(dirs["input"], env)

        # --- Stage 1: Validator ---
        path = move_message(path, dirs["processing"])
        transaction_validator.process(env["data"])
        env["source_agent"] = transaction_validator.AGENT_NAME
        audit.record(
            agent=transaction_validator.AGENT_NAME,
            transaction_id=txn_id,
            outcome=env["data"]["status"],
            source_account=txn.get("source_account"),
        )
        if env["data"]["status"] == "rejected":
            env["target_agent"] = "results"
            _hand_to(path, dirs["results"], env)
            continue

        # --- Stage 2: Fraud Detector ---
        env["target_agent"] = fraud_detector.AGENT_NAME
        path = _hand_to(path, dirs["output"], env)
        path = move_message(path, dirs["processing"])
        fraud_detector.process(env["data"])
        env["source_agent"] = fraud_detector.AGENT_NAME
        audit.record(
            agent=fraud_detector.AGENT_NAME,
            transaction_id=txn_id,
            outcome=f"{env['data']['risk_band']}:{env['data']['decision']}",
            risk_score=env["data"]["risk_score"],
        )

        # --- Stage 3: Settlement Processor ---
        env["target_agent"] = settlement_processor.AGENT_NAME
        path = _hand_to(path, dirs["output"], env)
        path = move_message(path, dirs["processing"])
        settlement_processor.process(env["data"])
        env["source_agent"] = settlement_processor.AGENT_NAME
        audit.record(
            agent=settlement_processor.AGENT_NAME,
            transaction_id=txn_id,
            outcome=env["data"]["settlement_status"],
            net_amount=env["data"]["net_amount"],
        )

        env["target_agent"] = "results"
        _hand_to(path, dirs["results"], env)

    audit.write(dirs["results"] / "audit-log.jsonl")
    summary = build_summary(base)
    write_summary(summary, base)
    return summary


def result_envelopes(base: Path = SHARED) -> list[dict]:
    """Final result *envelopes* only — skips summary/audit artifacts that share
    the ``*.json`` glob but are not messages."""
    return [e for e in read_messages(base / "results") if "message_id" in e]


def build_summary(base: Path = SHARED) -> dict:
    """Aggregate the final result envelopes into a summary dict."""
    results = result_envelopes(base)
    by_status: dict[str, int] = {}
    rejected, held, settled = [], [], []
    total_settled = Decimal("0.00")

    for env in results:
        data = env["data"]
        status = data.get("status", "unknown")
        by_status[status] = by_status.get(status, 0) + 1
        txn_id = data.get("transaction_id", "?")
        if status == "rejected":
            rejected.append({"transaction_id": txn_id, "reason": data.get("rejection_reason", "")})
        elif status == "held_for_review":
            held.append({"transaction_id": txn_id, "risk_score": data.get("risk_score")})
        elif status == "settled":
            settled.append({"transaction_id": txn_id, "net_amount": data.get("net_amount")})
            total_settled += Decimal(data.get("net_amount", "0.00"))

    return {
        "total": len(results),
        "by_status": by_status,
        "rejected": rejected,
        "held": held,
        "settled": settled,
        "total_settled_net": str(total_settled),
    }


def summary_text(summary: dict) -> str:
    """Render the summary as the human-readable text used by ``pipeline://summary``."""
    lines = [
        "=== Banking Pipeline Summary ===",
        f"Total transactions processed: {summary['total']}",
        "Outcomes by status:",
    ]
    for status, count in sorted(summary["by_status"].items()):
        lines.append(f"  - {status}: {count}")
    lines.append(f"Total settled (net): {summary['total_settled_net']}")
    if summary["rejected"]:
        lines.append("Rejected:")
        for r in summary["rejected"]:
            lines.append(f"  - {r['transaction_id']}: {r['reason']}")
    if summary["held"]:
        lines.append("Held for review:")
        for h in summary["held"]:
            lines.append(f"  - {h['transaction_id']} (risk {h['risk_score']})")
    return "\n".join(lines)


def write_summary(summary: dict, base: Path = SHARED) -> None:
    """Persist both JSON and text summaries into ``shared/results``."""
    results = base / "results"
    results.mkdir(parents=True, exist_ok=True)
    (results / "pipeline-summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    (results / "pipeline-summary.txt").write_text(summary_text(summary), encoding="utf-8")


def main() -> int:  # pragma: no cover - CLI entrypoint
    summary = run_pipeline()
    print(summary_text(summary))
    print(f"\nResults written to: {SHARED / 'results'}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
