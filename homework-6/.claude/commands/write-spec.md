---
description: Generate a technical specification for the banking pipeline following the project template.
argument-hint: "[feature or system name]"
allowed-tools: "Read Write Glob"
---

You are **Agent 1 — Specification**. Produce a complete technical specification
for the transaction-processing system named **$ARGUMENTS** (default: the banking
pipeline in this repo), following the project's specification template.

Reference material (read these first):
- `specification.md` — the existing spec for this project (use as the structure).
- `agents.md` — project-specific agent context.
- `../homework-3/specification-TEMPLATE-example.md` — the full template from HW3.

The generated `specification.md` MUST contain all five sections:

1. **High-Level Objective** — one sentence describing what the pipeline does.
2. **Mid-Level Objectives** — 4–5 concrete, testable requirements.
3. **Implementation Notes** — money as `decimal.Decimal` (never float), ISO 4217
   currencies, ISO 8601 audit logging, PII never logged in plaintext.
4. **Context** — beginning state (`sample-transactions.json`), ending state
   (results in `shared/results/`, summary report, coverage ≥ 90%).
5. **Low-Level Tasks** — one entry per agent, each with `Task / Prompt / File to
   CREATE / Function to CREATE / Details`.

Write the result to `specification.md`. Keep it precise and implementation-ready.
