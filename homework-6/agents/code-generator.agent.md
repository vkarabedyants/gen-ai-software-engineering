---
name: code-generator
description: Agent 2 — generates the multi-agent transaction-processing pipeline (validator, fraud detector, settlement) and orchestrator from the specification.
model: sonnet
tools: [Read, Write, Edit, Bash, Glob, Grep]
mcp: [context7]
skills: []
inputs:
  - specification.md
  - sample-transactions.json
outputs:
  - common/money.py
  - common/messages.py
  - common/audit.py
  - agents/transaction_validator.py
  - agents/fraud_detector.py
  - agents/settlement_processor.py
  - integrator.py
  - research-notes.md
---

# Agent 2 — Code Generation

**Role:** Implement exactly what the spec describes — the three cooperating
agents, the shared message protocol, and the integrator.

**Why sonnet:** this stage applies an already-approved spec; it is mechanical,
high-throughput generation rather than open-ended judgement.

**MCP — context7 (required):** while generating code, look up the chosen
framework docs and record **≥ 2 queries** in `research-notes.md`:
- `decimal` rounding for money (`/python/cpython`).
- `fastmcp` tool/resource decorators + stdio (`/prefecthq/fastmcp`).

**Responsibilities**
- Build `common/` helpers (money, messages, audit) first, then the three agents,
  then `integrator.py`.
- Ensure all 8 sample transactions reach `shared/results/` with valid envelopes.
