# 🧩 agents.md — Project context for the meta-agents

This file gives the four **meta-agents** the shared context they need to build and
maintain the banking pipeline. (The meta-agents are the deliverable workflows;
their *output* is the runnable pipeline in `agents/`, `common/`, `integrator.py`,
and `mcp/`.)

## Project at a glance

- **Goal:** process `sample-transactions.json` through Validator → Fraud Detector
  → Settlement Processor, communicating via JSON files in `shared/`.
- **Language/stack:** Python 3 (stdlib) + `fastmcp` for the MCP server + `pytest`
  for tests. No web framework — the pipeline is file-driven.
- **Run:** `python integrator.py`. **Test:** `python -m pytest`.

## Conventions every meta-agent must honor

| Area | Rule |
|------|------|
| Money | `decimal.Decimal` parsed from strings, `ROUND_HALF_UP`, 2 places. Never `float`. |
| Currency | ISO 4217 alphabetic codes only (`common/money.py`). |
| Messages | Standard envelope `{message_id, timestamp, source_agent, target_agent, message_type, data}`. |
| Audit | ISO 8601 timestamp + agent + transaction_id + outcome; mask account numbers (PII). |
| Tests | FIRST principles; isolate from real `shared/` with `tmp_path`; coverage ≥ 90% (gate 80%). |
| Determinism | No randomness/wall-clock in decisions, so outcomes are asserted exactly. |

## The four meta-agents

1. **`spec-writer`** → produces `specification.md` (via the `/write-spec` skill).
2. **`code-generator`** → produces the pipeline code; uses **context7** to look up
   `decimal` and `fastmcp` (documented in `research-notes.md`).
3. **`test-writer`** → produces the `tests/` suite and is backed by the coverage
   gate hook.
4. **`doc-writer`** → produces `README.md` (with author name + ASCII diagram) and
   `HOWTORUN.md`.

## Model selection rationale

Following the project convention (see the README table): **opus** for stages where
a wrong judgement corrupts everything downstream (spec correctness, test adequacy),
**sonnet** for mechanical generation stages (applying the spec to code, writing docs).
