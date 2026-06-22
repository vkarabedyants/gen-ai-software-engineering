# ▶️ HOWTORUN — Homework 5 (MCP Servers)

This guide covers **installing dependencies**, **running** each MCP server,
**connecting** the MCP configuration, and **using/testing** the custom `read`
tool.

---

## 0. Prerequisites

| Need | Why |
|------|-----|
| **Python 3.10+** (tested on 3.14) | custom FastMCP server + tests |
| **Node.js / `npx`** | runs the GitHub, Filesystem and Jira servers |
| **Claude Code** (or another MCP client) | to load `.mcp.json` |

Confirm:

```bash
python --version
node --version
```

---

## 1. Custom FastMCP server (Task 4) — install, run, test

```bash
cd custom-mcp-server

# install dependencies (includes fastmcp)
pip install -r requirements.txt

# run the full test suite (unit + integration). Expect: 31 passed
python -m pytest -q

# optional: coverage (expect 100% on server.py)
python -m pytest --cov=server --cov-report=term-missing

# start the MCP server over stdio (this is the command the client launches)
python server.py
```

`python server.py` prints a FastMCP banner to **stderr** and then waits on stdio
for an MCP client — that is correct; the process is meant to be spoken to over
the protocol, not used interactively.

### Use / test the `read` tool without a GUI client

```bash
# from custom-mcp-server/ — launches server.py and calls it as a real client
python - <<'PY'
import asyncio
from fastmcp import Client
from fastmcp.client.transports import StdioTransport

async def main():
    transport = StdioTransport(command="python", args=["server.py"])
    async with Client(transport) as c:
        print("tools:", [t.name for t in await c.list_tools()])
        print("read(4):", (await c.call_tool("read", {"word_count": 4})).data)
        print("resource:", (await c.read_resource("lorem://words/3"))[0].text)

asyncio.run(main())
PY
```

Expected:

```
tools: ['read']
read(4): Lorem ipsum dolor sit
resource: Lorem ipsum dolor
```

---

## 2. Connect the MCP configuration

The four servers are declared in [`.mcp.json`](.mcp.json) (identical copy in
[`mcp.json`](mcp.json)). With **Claude Code**, opening this folder auto-loads
`.mcp.json`; verify with:

```bash
claude mcp list
```

You can also register them ad-hoc:

```bash
# custom server
claude mcp add custom-lorem-mcp -- python custom-mcp-server/server.py
```

### Required credentials (set as environment variables — never commit them)

| Server | Variable | How to get it |
|--------|----------|----------------|
| GitHub | `GITHUB_PERSONAL_ACCESS_TOKEN` | GitHub → Settings → Developer settings → **Fine-grained PAT** (repo read scope) |
| Filesystem | *(none)* | path is set in `.mcp.json` (`…/homework-5`) |
| Jira (Atlassian) | *(OAuth)* | `mcp-remote` opens a browser to authorise the Atlassian account on first run |
| custom-lorem-mcp | *(none)* | pure local |

```bash
# example (PowerShell)
$env:GITHUB_PERSONAL_ACCESS_TOKEN = "github_pat_xxx"
```

---

## 3. Demonstrate each server

| Server | Prompt to run in the client | Evidence |
|--------|-----------------------------|----------|
| GitHub | "List the recent pull requests in this repository." | `docs/screenshots/github-mcp-result.png` |
| Filesystem | "List the files under the homework-5 folder." | `docs/screenshots/filesystem-mcp-result.png` |
| Jira | "Give me the tickets of the last 5 bugs on a project." | `docs/screenshots/jira-or-notion-mcp-result.png` |
| custom | "Use the read tool to return 5 words." / read `lorem://words`. | `docs/screenshots/custom-mcp-read-tool-result.png` |

---

## 4. Troubleshooting

- **`npx` downloads each run** — first launch of the GitHub/Filesystem/Jira
  servers fetches the package; subsequent runs are cached.
- **Custom server can't find `lorem-ipsum.md`** — it won't happen: the path is
  resolved relative to `server.py` (`Path(__file__).resolve().parent`), so the
  working directory does not matter.
- **Jira auth loop** — delete the `mcp-remote` cache (`~/.mcp-auth`) and re-run to
  re-authorise.
