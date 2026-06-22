# ▶️ HOWTORUN — Homework 6 (Multi-Agent Banking Pipeline)

## 0. Prerequisites

| Need | Why |
|------|-----|
| **Python 3.10+** (tested on 3.14) | pipeline + tests |
| **Node.js / `npx`** | only to run the `context7` MCP server |
| **Claude Code** (optional) | to load `.mcp.json`, skills, and the hook |

```bash
cd homework-6
pip install -r requirements.txt
```

---

## 1. Run the pipeline

```bash
python integrator.py
```

Expected: a summary printed to the console and these files written under
`shared/results/`:
- one `<uuid>.json` result envelope per transaction (8 total),
- `audit-log.jsonl`,
- `pipeline-summary.json` and `pipeline-summary.txt`.

All 8 sample transactions are accounted for: **6 settled, 1 rejected (TXN006 —
invalid currency `XYZ`), 1 held for review (TXN005 — $75k wire, risk 60)**.

---

## 2. Validate only (no processing)

```bash
python agents/transaction_validator.py --dry-run
```

Prints a table of `validated` / `rejected` with reasons and totals.

---

## 3. Tests & coverage

```bash
python -m pytest -q                        # 104 passed
python -m pytest --cov=. --cov-report=term-missing   # 100% (gate 80%, target 90%)
```

Tests are isolated from the real `shared/` (they use `tmp_path`).

---

## 4. Skills (Claude Code slash commands)

With the `homework-6` folder open in Claude Code:

| Command | Does |
|---------|------|
| `/run-pipeline` | runs `python integrator.py` and summarizes results |
| `/validate-transactions` | runs the validator in `--dry-run` |
| `/write-spec` | regenerates `specification.md` from the template |

(Defined in `.claude/commands/*.md`.)

---

## 5. Coverage-gate hook (blocks push < 80%)

Configured in `.claude/settings.json` → `.claude/hooks/coverage_gate.py`
(`PreToolUse` on `Bash`). On a `git push` it runs the suite and blocks if coverage
is below the threshold.

Try it directly (simulating the hook payload Claude Code sends on stdin):

```bash
# allowed (coverage 100% >= 80%)
echo '{"tool_input":{"command":"git push origin main"}}' | python .claude/hooks/coverage_gate.py
echo "exit=$?"   # 0

# blocked (force a high threshold to demonstrate the gate)
echo '{"tool_input":{"command":"git push origin main"}}' | COVERAGE_GATE_MIN=101 python .claude/hooks/coverage_gate.py
echo "exit=$?"   # 2  -> push blocked
```

---

## 6. MCP servers

`mcp.json` registers two servers:

```json
{
  "mcpServers": {
    "context7":        { "command": "npx",    "args": ["-y", "@upstash/context7-mcp@latest"] },
    "pipeline-status": { "command": "python", "args": ["mcp/server.py"] }
  }
}
```

Test the custom server without a GUI client (run the pipeline first so there are
results to query):

```bash
python integrator.py
python - <<'PY'
import importlib.util, asyncio
from pathlib import Path
from fastmcp import Client
spec = importlib.util.spec_from_file_location("srv", Path("mcp/server.py").resolve())
srv = importlib.util.module_from_spec(spec); spec.loader.exec_module(srv)
async def main():
    async with Client(srv.mcp) as c:
        print("tools:", [t.name for t in await c.list_tools()])
        print("TXN005:", (await c.call_tool("get_transaction_status", {"transaction_id":"TXN005"})).data)
        print("summary:", (await c.call_tool("list_pipeline_results", {})).data["by_status"])
asyncio.run(main())
PY
```

> Note: the folder is named `mcp/` to match the assignment. It is **not** importable
> as the `mcp` package (no `__init__.py`), so it never shadows the installed MCP
> SDK that FastMCP uses — the server is loaded by file path.

---

## 7. Docker (reproducible run + tests)

```bash
docker build -t hw6 .
docker run --rm hw6                  # runs the test suite (104 passed)
docker run --rm hw6 python integrator.py   # run the pipeline
```
