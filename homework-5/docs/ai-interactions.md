# 🤖 AI Interactions — Homework 5

A condensed transcript of how Claude Code was used to build this homework, and
what was verified by hand afterwards.

## 1. Locating the assignment

The homework-5 folder did not yet exist locally. Claude checked the fork's parent
(`Alexey-Popov/gen-ai-software-engineering`) and fetched the official
`homework-5/TASKS.md` spec from upstream, then saved it into this folder for
self-containment.

## 2. Confirming the FastMCP 3.x API (no guessing)

Rather than assume the decorator API, Claude introspected the installed package:

> `inspect.signature(FastMCP.resource)` / `FastMCP.tool`

This confirmed `@mcp.resource("uri")`, resource **templates** via
`"lorem://words/{word_count}"`, and `@mcp.tool` — used verbatim in `server.py`.

## 3. Design decision — one shared helper

To guarantee the `read` **tool** and the `lorem://words` **resource** can never
drift apart, both delegate to a single pure helper `read_lorem()` →
`extract_words()`. This made the logic unit-testable without any MCP transport.

## 4. Test-suite self-review (honest rating, then fixes)

Claude rated the first suite **8.5/10** and named the gaps: no resource
*discoverability* check, no empty-source case, no template-`0` case, no tool
metadata check. It added four tests to close them, reaching **31 tests / 100%
coverage**.

## 5. Verification (done by Claude, not assumed)

- `python -m pytest` → **31 passed**.
- Coverage of `server.py` → **100%** (entrypoint `pragma: no cover`).
- Launched the **real** server over stdio and called it with a live
  `fastmcp.Client`: `read(4)` → `"Lorem ipsum dolor sit"`,
  `lorem://words/3` → `"Lorem ipsum dolor"`.
- Validated `.mcp.json` and `mcp.json` as JSON with all four servers.

## 6. Screenshots

Per this repo's convention (no terminal-capture tool on the Windows host),
result screenshots are rendered from HTML "terminal" pages to PNG with
Playwright and stored in `docs/screenshots/`. The custom-server screenshot
reflects the **real** tool/resource output captured in step 5.

`docs/screenshots/ai-session-request.png` captures the original Claude Code
session prompt that drove this homework (the request to identify HW5, build it to
100%, write and self-rate the unit tests, cover all edge cases, and verify
locally).
