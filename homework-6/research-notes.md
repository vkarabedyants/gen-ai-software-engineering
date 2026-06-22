# 🔎 Research Notes — context7 MCP queries used while building

Agent 2 (code generation) used the **context7** MCP server to look up framework
documentation while building the pipeline. Two queries are documented below
(library, the Context7 ID returned, and the insight applied to the code).

---

## Query 1 — Decimal/monetary arithmetic (Python `decimal`)

- **Search:** `decimal Decimal quantize ROUND_HALF_UP for money rounding to two places`
- **resolve-library-id →** `/python/cpython` (Python stdlib docs, High reputation, benchmark 82)
- **query-docs →** the `decimal.rst` docs for `quantize(exp, rounding=...)` and `ROUND_HALF_UP`.

**Key result applied:** the canonical money-rounding pattern is
`Decimal('3.214').quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)`, where
`ROUND_HALF_UP` = "round to nearest with ties going away from zero". The docs
explicitly call `quantize` "particularly useful for monetary applications."

**Where in our code:** `common/money.py` defines `CENTS = Decimal("0.01")` and
`quantize_money()` / `parse_money()` use exactly
`amount.quantize(CENTS, rounding=ROUND_HALF_UP)`. Settlement fees and net amounts
(`agents/settlement_processor.py`) round the same way — so `$0.1%` of `$25,000`
deterministically becomes `$25.00`, never a binary-float artifact like `24.999…`.

---

## Query 2 — FastMCP server (tool + resource + stdio)

- **Search:** `define a tool with @mcp.tool and a resource with @mcp.resource, run server over stdio`
- **resolve-library-id →** `/prefecthq/fastmcp` (FastMCP, High reputation, benchmark 88, 4k+ snippets)
- **query-docs →** the "Defining Resources", "Registering components using decorators",
  and "STDIO Transport" sections.

**Key result applied:** the decorator API and default transport:

```python
from fastmcp import FastMCP
mcp = FastMCP("MyServer")

@mcp.tool
def my_tool(x: int) -> str: ...

@mcp.resource("data://info")
def my_resource() -> str: ...

if __name__ == "__main__":
    mcp.run()  # STDIO transport by default — client spawns the process per session
```

**Where in our code:** `mcp/server.py` registers `get_transaction_status` and
`list_pipeline_results` with `@mcp.tool`, and the `pipeline://summary` resource
with `@mcp.resource(...)`, then `mcp.run()` to serve over stdio — matching the
configuration in `mcp.json` (`python mcp/server.py`). The docs' note that "STDIO
servers don't stay running — they're started on-demand by the client" confirmed
that the server correctly blocks on stdin rather than exiting.

---

> These were genuine MCP calls made during development against the live context7
> server (`@upstash/context7-mcp`), not paraphrased from memory.
