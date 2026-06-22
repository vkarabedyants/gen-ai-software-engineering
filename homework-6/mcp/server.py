"""Custom FastMCP server that makes the banking pipeline queryable (Task 4).

Exposes:

* **Tool** ``get_transaction_status(transaction_id)`` — current status + key fields
  for one transaction, read from ``shared/results/``.
* **Tool** ``list_pipeline_results()`` — a summary of every processed transaction.
* **Resource** ``pipeline://summary`` — the latest pipeline-run summary as text.

Run with::

    python mcp/server.py        # stdio transport (what MCP clients use)
"""

from __future__ import annotations

import sys
from pathlib import Path

from fastmcp import FastMCP

# Make the homework-6 package root importable when launched as a script.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from integrator import build_summary, result_envelopes, summary_text  # noqa: E402

SHARED = ROOT / "shared"

mcp = FastMCP(
    name="pipeline-status",
    instructions=(
        "Query the banking pipeline. Use get_transaction_status(transaction_id) "
        "for one transaction, list_pipeline_results() for all, or read the "
        "pipeline://summary resource."
    ),
)


def _find(transaction_id: str) -> dict | None:
    """Return the final envelope data for a transaction id, or None."""
    for env in result_envelopes(SHARED):
        if env["data"].get("transaction_id") == transaction_id:
            return env["data"]
    return None


@mcp.tool
def get_transaction_status(transaction_id: str) -> dict:
    """Return the current pipeline status and key fields for a transaction.

    If the id is unknown, returns ``{"transaction_id": ..., "found": false}``.
    """
    data = _find(transaction_id)
    if data is None:
        return {"transaction_id": transaction_id, "found": False}
    return {
        "transaction_id": transaction_id,
        "found": True,
        "status": data.get("status"),
        "risk_score": data.get("risk_score"),
        "risk_band": data.get("risk_band"),
        "net_amount": data.get("net_amount"),
        "rejection_reason": data.get("rejection_reason"),
    }


@mcp.tool
def list_pipeline_results() -> dict:
    """Return a summary of all processed transactions (counts + per-outcome lists)."""
    return build_summary(SHARED)


@mcp.resource(
    "pipeline://summary",
    name="pipeline-summary",
    title="Latest pipeline run summary",
    description="Human-readable summary of the most recent pipeline run.",
    mime_type="text/plain",
)
def pipeline_summary() -> str:
    """Resource: the latest run summary as text."""
    return summary_text(build_summary(SHARED))


if __name__ == "__main__":  # pragma: no cover - process entrypoint
    mcp.run()
