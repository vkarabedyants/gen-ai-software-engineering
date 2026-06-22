"""Custom MCP server (Homework 5, Task 4) built with FastMCP.

What this server exposes
------------------------
* **Resource** ``lorem://words`` — a URI Claude can *read from*. It returns the
  first ``DEFAULT_WORD_COUNT`` (30) words of :data:`LOREM_FILE`.
* **Resource template** ``lorem://words/{word_count}`` — same source, but the
  number of words is taken from the URI (e.g. ``lorem://words/5``).
* **Tool** ``read`` — an *action* Claude can call. It accepts an optional
  ``word_count`` argument (default 30) and returns exactly that many words from
  the resource file.

Resources vs. Tools (the distinction this homework asks us to explain)
---------------------------------------------------------------------
* **Resources** are addressable URIs that Claude can *read* to pull content into
  context — files, API responses, database rows. They are side-effect free and
  identified by a URI.
* **Tools** are *actions* Claude can *invoke* to perform an operation — read a
  file, run a command, call an API. They take arguments and return a result.

Here the same underlying content is offered both ways on purpose: as a passive
resource and as an active ``read`` tool, so either MCP access pattern works.

Run with::

    python server.py            # stdio transport (what MCP clients use)
"""

from __future__ import annotations

from pathlib import Path

from fastmcp import FastMCP

#: Default number of words returned when the caller does not specify a count.
DEFAULT_WORD_COUNT = 30

#: Source text the resource and tool read from. Resolved relative to this file
#: so the server works regardless of the current working directory.
LOREM_FILE = Path(__file__).resolve().parent / "lorem-ipsum.md"

mcp = FastMCP(
    name="custom-lorem-mcp",
    instructions=(
        "Serves word-limited slices of a lorem-ipsum document. Read the "
        "'lorem://words' resource or call the 'read' tool with a word_count."
    ),
)


def extract_words(text: str, word_count: int = DEFAULT_WORD_COUNT) -> str:
    """Return the first ``word_count`` whitespace-separated words of ``text``.

    Words are split on any run of whitespace, so newlines and repeated spaces in
    the source file collapse cleanly. If ``word_count`` exceeds the number of
    available words, every word is returned (we cannot invent more).

    >>> extract_words("one two three four", 2)
    'one two'
    >>> extract_words("one two three", 0)
    ''
    >>> extract_words("one two", 10)
    'one two'

    :raises TypeError: if ``word_count`` is not a real integer (``bool`` is
        rejected even though it subclasses ``int``).
    :raises ValueError: if ``word_count`` is negative.
    """
    if isinstance(word_count, bool) or not isinstance(word_count, int):
        raise TypeError(f"word_count must be an int, got {type(word_count).__name__}")
    if word_count < 0:
        raise ValueError(f"word_count must be >= 0, got {word_count}")
    return " ".join(text.split()[:word_count])


def read_lorem(word_count: int = DEFAULT_WORD_COUNT, *, path: Path = LOREM_FILE) -> str:
    """Read ``path`` and return its first ``word_count`` words.

    :raises FileNotFoundError: if ``path`` does not exist.
    :raises TypeError | ValueError: propagated from :func:`extract_words`.
    """
    text = path.read_text(encoding="utf-8")
    return extract_words(text, word_count)


@mcp.resource(
    "lorem://words",
    name="lorem-ipsum-default",
    title="Lorem ipsum (default 30 words)",
    description="First 30 words of the lorem-ipsum source document.",
    mime_type="text/plain",
)
def lorem_default() -> str:
    """Resource: the default 30-word slice."""
    return read_lorem(DEFAULT_WORD_COUNT)


@mcp.resource(
    "lorem://words/{word_count}",
    name="lorem-ipsum-words",
    title="Lorem ipsum (N words)",
    description="First {word_count} words of the lorem-ipsum source document.",
    mime_type="text/plain",
)
def lorem_words(word_count: int) -> str:
    """Resource template: the first ``word_count`` words (count comes from URI)."""
    return read_lorem(word_count)


@mcp.tool
def read(word_count: int = DEFAULT_WORD_COUNT) -> str:
    """Read up to ``word_count`` words from the lorem-ipsum document.

    Mirrors the ``lorem://words`` resource as a callable tool so clients that
    prefer tool calls over resource reads get the same content.
    """
    return read_lorem(word_count)


if __name__ == "__main__":  # pragma: no cover - process entrypoint
    mcp.run()
