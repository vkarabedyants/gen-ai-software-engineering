"""Tests for the custom FastMCP server (mcp/server.py).

The server module is loaded via importlib under a unique name — it must NOT be
imported as ``mcp.server`` (that resolves to the installed MCP SDK, not our
file). The server's ``SHARED`` is repointed at an isolated tmp tree that we
populate by running the real pipeline, so tests never touch the repo's
``shared/``. Async calls are wrapped in ``asyncio.run`` (no plugin needed).
"""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path

import pytest
from fastmcp import Client

from integrator import SAMPLE, run_pipeline

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def server(tmp_path):
    """Load mcp/server.py in isolation, pointed at a freshly-run tmp pipeline."""
    base = tmp_path / "shared"
    run_pipeline(sample_path=SAMPLE, base=base)
    spec = importlib.util.spec_from_file_location(
        "pipeline_mcp_server", ROOT / "mcp" / "server.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.SHARED = base  # isolate from the real shared/
    return mod


def _run(coro):
    return asyncio.run(coro)


def test_tools_registered(server):
    async def go():
        async with Client(server.mcp) as c:
            return sorted(t.name for t in await c.list_tools())
    assert _run(go()) == ["get_transaction_status", "list_pipeline_results"]


def test_get_status_settled(server):
    async def go():
        async with Client(server.mcp) as c:
            return (await c.call_tool("get_transaction_status",
                                      {"transaction_id": "TXN001"})).data
    data = _run(go())
    assert data["found"] is True and data["status"] == "settled"


def test_get_status_rejected_includes_reason(server):
    async def go():
        async with Client(server.mcp) as c:
            return (await c.call_tool("get_transaction_status",
                                      {"transaction_id": "TXN006"})).data
    data = _run(go())
    assert data["status"] == "rejected"
    assert "XYZ" in data["rejection_reason"]


def test_get_status_held(server):
    async def go():
        async with Client(server.mcp) as c:
            return (await c.call_tool("get_transaction_status",
                                      {"transaction_id": "TXN005"})).data
    data = _run(go())
    assert data["status"] == "held_for_review" and data["risk_score"] == 60


def test_get_status_unknown(server):
    async def go():
        async with Client(server.mcp) as c:
            return (await c.call_tool("get_transaction_status",
                                      {"transaction_id": "NOPE"})).data
    assert _run(go()) == {"transaction_id": "NOPE", "found": False}


def test_list_pipeline_results(server):
    async def go():
        async with Client(server.mcp) as c:
            return (await c.call_tool("list_pipeline_results", {})).data
    data = _run(go())
    assert data["total"] == 8
    assert data["by_status"]["settled"] == 6
    assert data["total_settled_net"] == "40074.99"


def test_pipeline_summary_resource(server):
    async def go():
        async with Client(server.mcp) as c:
            return (await c.read_resource("pipeline://summary"))[0].text
    text = _run(go())
    assert "Banking Pipeline Summary" in text and "TXN006" in text
