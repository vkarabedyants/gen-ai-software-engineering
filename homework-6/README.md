# 🏦 Homework 6 — AI-Powered Multi-Agent Banking Pipeline (Final Capstone)

**Created by Victor Karabedyants**
**Course:** GenAI and Agentic AI for Software Engineering

Four **meta-agents** (Spec → Code → Tests → Docs) build and maintain a working
**transaction-processing pipeline**. The pipeline runs three cooperating agents
that pass JSON messages through shared directories, then exposes its results over
a custom **FastMCP** server. A coverage-gate **hook** blocks `git push` below 80%.

---

## What the system does

It ingests a batch of raw bank transactions (`sample-transactions.json`) and runs
each one through a chain of agents:

1. **Transaction Validator** rejects malformed records (missing fields, bad
   amount, non-ISO-4217 currency, illegal negative amounts).
2. **Fraud Detector** assigns a deterministic risk score from explicit signals and
   decides `approve` / `review` / `hold`.
3. **Settlement Processor** computes fees and the net settled amount (exact decimal
   math) for everything that isn't held.

Every step is audit-logged (PII-masked) and the run ends with a summary in
`shared/results/`. The custom MCP server lets a client query any transaction's
status or the whole run.

---

## Architecture

```
              sample-transactions.json
                        │
                        ▼
                 ┌──────────────┐
   integrator →  │ wrap each txn │  (JSON message envelope)
                 │ in an envelope│
                 └──────┬───────┘
                        ▼
   shared/input ──▶ [ Transaction Validator ] ──reject──▶ shared/results
                        │ validated                         (reason logged)
                        ▼
   shared/output ─▶ [ Fraud Detector ] ── hold ──────────▶ shared/results
                        │ approve / review                  (held_for_review)
                        ▼
   shared/output ─▶ [ Settlement Processor ] ────────────▶ shared/results
                        (fee + net, ROUND_HALF_UP)          (settled)
                        │
                        ▼
        audit-log.jsonl + pipeline-summary.{json,txt}
                        │
                        ▼
        ┌───────────────────────────────────┐
        │  Custom FastMCP server (mcp/)      │
        │  • get_transaction_status(id)      │
        │  • list_pipeline_results()         │
        │  • resource pipeline://summary     │
        └───────────────────────────────────┘
```

---

## Agent responsibilities

| Agent | Responsibility |
|-------|----------------|
| **Transaction Validator** (`agents/transaction_validator.py`) | Field/amount/currency validation; `--dry-run` table for the `/validate-transactions` skill. |
| **Fraud Detector** (`agents/fraud_detector.py`) | Additive risk model → score, band, decision, factor list. |
| **Settlement Processor** (`agents/settlement_processor.py`) | Wire fee (0.1%, $1 floor) + net amount; parks `hold`; keeps refund sign. |
| **Integrator** (`integrator.py`) | Orchestrates the chain over `shared/`, writes audit log + summary. |
| **Meta-agents** (`agents/*.agent.md`) | Spec / Code / Tests / Docs workflows that produced the above. |

### Fraud risk model

| Signal | Points | Example txn |
|--------|--------|-------------|
| amount > $50,000 | +50 | TXN005 ($75k) |
| amount > $10,000 | +30 | TXN002 ($25k) |
| $9,000 ≤ amount < $10,000 (structuring) | +25 | TXN003 ($9,999.99) |
| off-hours 00:00–05:59 | +15 | TXN004 (02:47) |
| cross-border (non-US / non-USD) | +20 | TXN004 (EUR/DE) |
| wire_transfer | +10 | TXN002, TXN005 |

Bands: `0–29 low → approve`, `30–59 medium → review`, `60+ high → hold`.

---

## Tech stack

| Layer | Choice | Why |
|-------|--------|-----|
| Language | Python 3 (stdlib) | Pipeline is file-driven; no framework needed |
| Money | `decimal.Decimal`, `ROUND_HALF_UP` | Exact cents, never float |
| MCP server | `fastmcp` | Custom `pipeline-status` server |
| Docs MCP | `@upstash/context7-mcp` | Looked up `decimal` + `fastmcp` (see `research-notes.md`) |
| Tests | `pytest` + `pytest-cov` | 104 tests, 100% coverage |
| Automation | Claude Code **skills** + **hook** | `/run-pipeline`, `/validate-transactions`, coverage gate |

---

## MCP servers (`mcp.json`)

| Server | Type | Purpose |
|--------|------|---------|
| `context7` | external | Framework docs during code generation (2+ queries logged) |
| `pipeline-status` | custom (FastMCP, `mcp/server.py`) | `get_transaction_status`, `list_pipeline_results`, `pipeline://summary` |

---

## Skills & hook

- `/run-pipeline` — runs `python integrator.py` and summarizes results.
- `/validate-transactions` — runs the validator in `--dry-run` and reports a table.
- `/write-spec` — regenerates `specification.md` from the template (Agent 1).
- **Coverage gate** (`.claude/settings.json` + `.claude/hooks/coverage_gate.py`) —
  a `PreToolUse` hook that runs the suite and **blocks `git push` if coverage < 80%**.

---

## ✅ Verification

| Check | Result |
|-------|--------|
| `python integrator.py` — all 8 txns reach `shared/results/` | ✓ (6 settled, 1 rejected, 1 held) |
| Tests (`python -m pytest`) | **104 passed** |
| Coverage (`--cov=.`) incl. `mcp/server.py` | **100%** (gate 80%, target 90%) |
| Custom MCP server — tools + resource via in-memory client | ✓ |
| context7 — 2 real queries documented | ✓ (`research-notes.md`) |
| Coverage-gate hook blocks push < threshold | ✓ (verified: exit 2 + deny) |
| Docker build + tests | ✓ |

Run summary (`pipeline-summary.txt`):

```
=== Banking Pipeline Summary ===
Total transactions processed: 8
Outcomes by status:
  - held_for_review: 1
  - rejected: 1
  - settled: 6
Total settled (net): 40074.99
Rejected:
  - TXN006: unknown currency: XYZ
Held for review:
  - TXN005 (risk 60)
```

---

## 🤖 How AI was used

Built with Claude Code as four meta-agents. AI was used to design the deterministic
risk model from the sample's edge cases, look up `decimal`/`fastmcp` docs via
**context7** (logged in `research-notes.md`), write the test suite and self-review
it for gaps, and **empirically verify** the coverage hook actually blocks a push
(not assumed). See [`docs/ai-interactions.md`](docs/ai-interactions.md).

---

## 📸 Screenshots

See [`docs/screenshots/`](docs/screenshots/).

**Pipeline run** — `python integrator.py`
![pipeline run](docs/screenshots/pipeline-run.png)

**Test coverage** — 104 passed, 100%
![test coverage](docs/screenshots/test-coverage.png)

**`/run-pipeline` skill**
![run-pipeline skill](docs/screenshots/skill-run-pipeline.png)

**Coverage-gate hook firing** (allow at ≥80%, block otherwise)
![hook trigger](docs/screenshots/hook-trigger.png)

**MCP** — context7 query + custom `pipeline-status` tool call
![mcp interaction](docs/screenshots/mcp-interaction.png)

## ▶️ Run it

See [`HOWTORUN.md`](HOWTORUN.md). Quick start:

```bash
pip install -r requirements.txt
python integrator.py          # run the pipeline
python -m pytest -q           # 104 passed
```
