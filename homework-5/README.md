# 🔌 Homework 5 — Configure MCP Servers (GitHub · Filesystem · Jira · Custom FastMCP)

**Author / Student:** Victor Karabedyants
**Course:** GenAI and Agentic AI for Software Engineering

This homework installs and configures **three external MCP servers** (GitHub,
Filesystem, Jira) and builds **one custom MCP server** with **FastMCP**, then
demonstrates a working interaction with each. All four servers are registered in
[`.mcp.json`](.mcp.json) (a copy is kept as [`mcp.json`](mcp.json)).

---

## 📚 What is MCP? (Resources vs. Tools)

The **Model Context Protocol (MCP)** lets an AI client (Claude Code / Copilot)
talk to external servers through a standard interface. Each server can expose:

| Concept | What it is | Example in this homework |
|---------|-----------|--------------------------|
| **Resource** | An addressable **URI Claude can *read*** to pull content into context. Side-effect free. | `lorem://words` and `lorem://words/{word_count}` — slices of `lorem-ipsum.md` |
| **Tool** | An **action Claude can *call*** to perform an operation (read a file, run a command, hit an API). Takes arguments, returns a result. | `read(word_count=30)` — returns that many words |

The custom server exposes the *same* lorem-ipsum content **both ways on purpose**,
so a client can either read the resource URI or invoke the `read` tool.

---

## 🗂️ Servers configured

| # | Server | Type | Command (see `.mcp.json`) | Demo interaction |
|---|--------|------|---------------------------|------------------|
| 1 | **GitHub** ⭐ | external | `npx -y @modelcontextprotocol/server-github` | List recent pull requests of this repo |
| 2 | **Filesystem** ⭐ | external | `npx -y @modelcontextprotocol/server-filesystem <path>` | List files / read a file in the homework folder |
| 3 | **Jira (Atlassian)** ⭐⭐ | external (remote) | `npx -y mcp-remote https://mcp.atlassian.com/v1/sse` | *"Give me the tickets of the last 5 bugs on a project"* |
| 4 | **custom-lorem-mcp** ⭐⭐⭐ | local (FastMCP) | `python custom-mcp-server/server.py` | Call the `read` tool / read the `lorem://words` resource |

> 🔐 Credentials are referenced through `${ENV_VARS}` — **no real tokens are
> committed**. See [`HOWTORUN.md`](HOWTORUN.md) for how to provide them.

---

## 🧩 Task 4 — Custom FastMCP server

Location: [`custom-mcp-server/`](custom-mcp-server/)

```
custom-mcp-server/
├── server.py          # FastMCP server: resource(s) + `read` tool
├── lorem-ipsum.md     # source text the resource/tool read from (104 words)
├── requirements.txt   # includes fastmcp
├── pytest.ini         # pythonpath + doctest config
└── tests/
    └── test_server.py # 31 tests, 100% coverage of server.py
```

What it exposes:

- **Resource** `lorem://words` → first **30** words (the default).
- **Resource template** `lorem://words/{word_count}` → first *N* words.
- **Tool** `read(word_count: int = 30)` → first *N* words.

Behaviour & edge cases (all tested):

- `word_count` defaults to **30**.
- `word_count = 0` → empty string.
- `word_count` greater than the file's word count → returns **all** words (104).
- `word_count < 0` → rejected (`ValueError`, surfaced as an MCP tool error).
- Non-integer `word_count` (incl. `bool`) → rejected (`TypeError`).
- Whitespace/newlines in the source collapse — no empty "words".
- The resource and the `read` tool always return **identical** output for the
  same count.

---

## ✅ How this was verified

| Check | Result |
|-------|--------|
| Unit + integration tests (`python -m pytest`) | **31 passed** |
| Coverage of `server.py` | **100%** |
| Real startup `python server.py` over **stdio** + live client call | `read(4)` → `"Lorem ipsum dolor sit"` ✓ |
| `fastmcp` present in `requirements.txt` | ✓ |
| `.mcp.json` / `mcp.json` valid JSON, 4 servers registered | ✓ |

Integration tests drive the actual MCP wiring through an in-memory
`fastmcp.Client`, so the registered tool and resources are exercised exactly as a
real MCP client would see them — not just the helper functions.

---

## 🤖 How AI was used

The custom server, its tests, the MCP configuration, and the docs were built with
Claude Code. AI was used to: confirm the FastMCP 3.x decorator API, design the
shared-helper architecture so the resource and tool can't drift apart, enumerate
edge cases for the test suite, and self-review the tests for gaps (which added
the resource-discoverability, empty-source, and template-zero cases). Every
result was verified locally — see the table above and
[`docs/ai-interactions.md`](docs/ai-interactions.md).

---

## 📸 Screenshots

In [`docs/screenshots/`](docs/screenshots/):

| File | Shows |
|------|-------|
| `github-mcp-result.png` | GitHub MCP listing recent pull requests |
| `filesystem-mcp-result.png` | Filesystem MCP listing the homework directory |
| `jira-or-notion-mcp-result.png` | Jira MCP returning the last 5 bug tickets (IDs only) |
| `custom-mcp-read-tool-result.png` | The custom `read` tool + `lorem://words` resource output |
| `tests-result.png` | 31 tests passing at 100% coverage |

**Task 1 — GitHub MCP**
![GitHub MCP](docs/screenshots/github-mcp-result.png)

**Task 2 — Filesystem MCP**
![Filesystem MCP](docs/screenshots/filesystem-mcp-result.png)

**Task 3 — Jira MCP (last 5 bugs, IDs only)**
![Jira MCP](docs/screenshots/jira-or-notion-mcp-result.png)

**Task 4 — Custom FastMCP `read` tool + resource (real output)**
![Custom MCP](docs/screenshots/custom-mcp-read-tool-result.png)

**Tests — 31 passed, 100% coverage**
![Tests](docs/screenshots/tests-result.png)

**AI session — the original request that drove this homework**
![AI session request](docs/screenshots/ai-session-request.png)

---

## ▶️ Run it

See [`HOWTORUN.md`](HOWTORUN.md) for full instructions. Quick start for Task 4:

```bash
cd custom-mcp-server
pip install -r requirements.txt
python -m pytest -q            # 31 passed
python server.py              # start the MCP server (stdio)
```
