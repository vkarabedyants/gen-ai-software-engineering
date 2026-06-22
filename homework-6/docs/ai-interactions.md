# 🤖 AI Interactions — Homework 6

How Claude Code (acting as the four meta-agents) built this capstone, and what was
verified by hand.

## 1. Locating the assignment
The real HW6 spec lives only in the upstream course repo
(`Alexey-Popov/gen-ai-software-engineering/homework-6/`). Claude fetched `TASKS.md`
and `sample-transactions.json` and saved them into the folder.

## 2. Planning first (Agent 1)
Before coding, Claude analysed the 8 sample transactions and found they encode
deliberate edge cases — invalid currency `XYZ`, a negative refund, `$9,999.99`
just under the $10k reporting threshold (structuring), a `02:47` off-hours
cross-border payment, and $25k/$75k high-value wires. These directly shaped the
validator rules and the deterministic fraud-risk model. The plan was approved
(Python, 3 pipeline agents) before any files were written.

## 3. Research via context7 MCP (Agent 2)
Two **real** context7 queries were made during code generation and logged in
`research-notes.md`:
- `/python/cpython` → `Decimal.quantize(..., ROUND_HALF_UP)` money pattern.
- `/prefecthq/fastmcp` → `@mcp.tool` / `@mcp.resource` decorators + stdio `mcp.run()`.

## 4. Building the pipeline (Agent 2)
`common/` helpers first (money, messages, audit), then the three agents, then the
integrator. Ran `python integrator.py`: all 8 transactions reached
`shared/results/` (6 settled, 1 rejected, 1 held). The settled net `$40074.99`
was checked against a by-hand sum, including the `-$100` refund.

## 5. Tests + self-review (Agent 3)
Wrote unit tests per agent/helper + an isolated full-pipeline integration test +
an in-memory MCP-client test. Self-reviewed for gaps and added boundary cases
(structuring floor, off-hours boundaries, refund sign, PII non-leak). Result:
**104 tests, 100% coverage** (gate 80%, target 90%).

## 6. The coverage hook was verified, not assumed
The `PreToolUse` coverage-gate hook was exercised directly with crafted stdin:
- non-push command → no-op (exit 0),
- `git push` at 100% coverage / threshold 80 → **allowed** (exit 0),
- `git push` with `COVERAGE_GATE_MIN=101` → **blocked** (exit 2 + deny JSON).

## 7. A subtle trap caught early
The required folder name `mcp/` would shadow the installed `mcp` SDK that FastMCP
depends on. Claude confirmed (by import test) that the real package — a *regular*
package with `__init__.py` — wins over the local namespace dir, and loads the
custom server by **file path** (importlib) in tests rather than `import mcp.server`.

## 8. Documentation (Agent 4)
`README.md` (author name, ASCII diagram, tech + risk-model tables), `HOWTORUN.md`,
and the screenshots below.

## 9. Screenshots
Per repo convention (no terminal capture on Windows), screenshots are rendered
from HTML "terminal" pages to PNG with Playwright. The pipeline, coverage, and
MCP screenshots reflect real captured output.
