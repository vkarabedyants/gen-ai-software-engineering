"""Tests for the custom FastMCP server (Homework 5, Task 4).

Two layers:

* **Unit** — exercise the pure helpers :func:`extract_words` / :func:`read_lorem`
  directly, including every edge case (zero, negative, over-count, missing file,
  whitespace collapsing, type rejection).
* **Integration** — drive the *actual* MCP wiring through an in-memory
  ``fastmcp.Client`` so we prove the registered tool and resources behave
  exactly as a real MCP client (Claude Code) would see them.

Integration tests are plain sync functions that wrap the async client in
``asyncio.run`` — no pytest-asyncio configuration required.

Run from ``homework-5/custom-mcp-server``::

    python -m pytest -q
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from fastmcp import Client

import server
from server import DEFAULT_WORD_COUNT, extract_words, read_lorem

TOTAL_WORDS = 104  # words in the shipped lorem-ipsum.md (asserted below too)


# --------------------------------------------------------------------------- #
# Unit tests: extract_words
# --------------------------------------------------------------------------- #

def test_extract_words_returns_requested_count():
    assert extract_words("one two three four five", 3) == "one two three"


def test_extract_words_default_is_thirty_words():
    text = " ".join(f"w{i}" for i in range(100))
    assert len(extract_words(text).split()) == DEFAULT_WORD_COUNT == 30


def test_extract_words_zero_returns_empty_string():
    assert extract_words("one two three", 0) == ""


def test_extract_words_over_count_returns_all_available():
    assert extract_words("one two", 999) == "one two"


def test_extract_words_empty_source_returns_empty():
    assert extract_words("", 30) == ""
    assert extract_words("   \n\t  ", 30) == ""


def test_extract_words_collapses_arbitrary_whitespace():
    # newlines + double spaces in the source must not create empty "words".
    assert extract_words("one\n\ntwo   three\tfour", 4) == "one two three four"


def test_extract_words_exact_count_invariant():
    text = " ".join(f"w{i}" for i in range(50))
    for n in (0, 1, 7, 30, 50):
        assert len(extract_words(text, n).split()) == min(n, 50)


def test_extract_words_negative_raises_value_error():
    with pytest.raises(ValueError):
        extract_words("one two", -1)


@pytest.mark.parametrize("bad", [True, False, 1.5, "3", None])
def test_extract_words_non_int_raises_type_error(bad):
    # bool is explicitly rejected even though it subclasses int.
    with pytest.raises(TypeError):
        extract_words("one two three", bad)


# --------------------------------------------------------------------------- #
# Unit tests: read_lorem (file-backed)
# --------------------------------------------------------------------------- #

def test_read_lorem_default_returns_thirty_words():
    assert len(read_lorem().split()) == 30


def test_read_lorem_respects_word_count():
    assert len(read_lorem(7).split()) == 7


def test_read_lorem_over_count_caps_at_total():
    assert len(read_lorem(10_000).split()) == TOTAL_WORDS


def test_shipped_lorem_file_has_expected_total():
    # Guards the TOTAL_WORDS constant and the deliverable's source document.
    assert len(server.LOREM_FILE.read_text(encoding="utf-8").split()) == TOTAL_WORDS
    assert TOTAL_WORDS >= DEFAULT_WORD_COUNT  # default must be satisfiable


def test_read_lorem_custom_path(tmp_path: Path):
    p = tmp_path / "sample.md"
    p.write_text("alpha beta gamma delta", encoding="utf-8")
    assert read_lorem(2, path=p) == "alpha beta"


def test_read_lorem_missing_file_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        read_lorem(path=tmp_path / "does-not-exist.md")


# --------------------------------------------------------------------------- #
# Integration tests: real MCP tool/resource wiring via in-memory Client
# --------------------------------------------------------------------------- #

def _run(coro):
    return asyncio.run(coro)


def test_tool_read_is_registered():
    async def go():
        async with Client(server.mcp) as c:
            return [t.name for t in await c.list_tools()]
    assert "read" in _run(go())


def test_tool_read_has_description_and_schema():
    async def go():
        async with Client(server.mcp) as c:
            return next(t for t in await c.list_tools() if t.name == "read")
    tool = _run(go())
    assert tool.description  # non-empty docstring exposed to the client
    assert "word_count" in tool.inputSchema["properties"]


def test_resources_are_discoverable():
    async def go():
        async with Client(server.mcp) as c:
            resources = [str(r.uri) for r in await c.list_resources()]
            templates = [t.uriTemplate for t in await c.list_resource_templates()]
            return resources, templates
    resources, templates = _run(go())
    assert "lorem://words" in resources
    assert any("{word_count}" in t for t in templates)


def test_resource_template_zero_returns_empty():
    async def go():
        async with Client(server.mcp) as c:
            return (await c.read_resource("lorem://words/0"))[0].text
    assert _run(go()) == ""


def test_tool_read_default_returns_thirty_words():
    async def go():
        async with Client(server.mcp) as c:
            return (await c.call_tool("read", {})).data
    assert len(_run(go()).split()) == 30


def test_tool_read_custom_count():
    async def go():
        async with Client(server.mcp) as c:
            return (await c.call_tool("read", {"word_count": 5})).data
    assert len(_run(go()).split()) == 5


def test_tool_read_zero_returns_empty():
    async def go():
        async with Client(server.mcp) as c:
            return (await c.call_tool("read", {"word_count": 0})).data
    assert _run(go()) == ""


def test_tool_read_negative_is_rejected():
    async def go():
        async with Client(server.mcp) as c:
            return await c.call_tool("read", {"word_count": -3})
    with pytest.raises(Exception):  # surfaced as an MCP tool error
        _run(go())


def test_resource_default_returns_thirty_words():
    async def go():
        async with Client(server.mcp) as c:
            return (await c.read_resource("lorem://words"))[0].text
    assert len(_run(go()).split()) == 30


def test_resource_template_returns_requested_words():
    async def go():
        async with Client(server.mcp) as c:
            return (await c.read_resource("lorem://words/8"))[0].text
    assert len(_run(go()).split()) == 8


def test_tool_and_resource_agree():
    async def go():
        async with Client(server.mcp) as c:
            tool_out = (await c.call_tool("read", {"word_count": 12})).data
            res_out = (await c.read_resource("lorem://words/12"))[0].text
            return tool_out, res_out
    tool_out, res_out = _run(go())
    assert tool_out == res_out
    assert len(tool_out.split()) == 12
