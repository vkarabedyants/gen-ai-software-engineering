# AI Interactions — Homework 2

> **Tool:** Claude Code (Anthropic) — `claude-opus-4-7` (1M context), CLI on Windows 11 / PowerShell.
> **Session date:** 2026-05-25
> **Author:** Victor

This file is a textual stand-in for the "screenshot of AI tool interactions"
deliverable. It is a faithful summary of the prompt that started this
homework and what the assistant did in response.

---

## Prompt

> да, /goal сделай homework-2, как закончишь - перероверь.

The user had finished homework 1 in an earlier turn of the same session;
both HW1 conventions (FastAPI, Pydantic v2, unified `{error, details}`
envelope, Docker-friendly, test-first) carried over.

## What the assistant did

1. **Read the spec** in `homework-2/TASKS.md`:
   - Multi-format import (CSV/JSON/XML)
   - Auto-classification by category and priority
   - Test suite with >85% coverage and target counts per file
   - Four documentation files for distinct audiences with ≥3 Mermaid diagrams
   - Integration and performance tests

2. **Started a fresh branch** `homework-2-submission` off `main`.

3. **Scaffolded the project** following HW1's layered shape:
   ```
   src/
     models.py        # Pydantic v2 + enums + email validator
     storage.py       # in-memory TicketStore with reset()
     classifier.py    # keyword regex scorer
     importers.py     # parse_csv / parse_json / parse_xml
     routes/tickets.py
     main.py          # app factory + unified error handlers
   fixtures/          # generate.py emits all sample files deterministically
   tests/             # one file per concern, total 60 tests
   ```

4. **Implemented all five tasks**:
   - 8 REST endpoints (CRUD + import + auto-classify) on `/tickets`
   - Keyword classifier with category, priority, confidence, reasoning, keywords
   - Multipart import flow: format detection → parse → per-row Pydantic
     validation → import summary with per-row failure details
   - Auto-classify flag for both single-create and bulk-import
   - `?override=true` toggle so manual values dominate by default

5. **Generated deterministic sample fixtures** (PRNG seed `20260525`):
   - `sample_tickets.csv` — 50 tickets
   - `sample_tickets.json` — 20 tickets
   - `sample_tickets.xml` — 30 tickets
   - `invalid_tickets.*` for negative tests
   - `malformed.*` for parse-error paths

6. **Wrote 60 API-level pytest tests** across 8 files, hitting the file-count
   target from the spec:
   - `test_ticket_api` (11)
   - `test_ticket_model` (9)
   - `test_import_csv` (6) / `test_import_json` (5) / `test_import_xml` (5)
   - `test_categorization` (10+, includes parametrised cases — 14 total)
   - `test_integration` (5)
   - `test_performance` (5)

7. **Added 88 focused unit tests** under `tests/unit/` after the user asked
   for unit coverage on the key components. Tests exercise `classifier`,
   `importers`, `storage`, and `models` directly without the HTTP layer:
   - `tests/unit/test_classifier_unit.py` (20) — confidence math, keyword
     compilation, priority precedence, case insensitivity, empty input
   - `tests/unit/test_importers_unit.py` (24) — `parse_csv/json/xml`,
     `_split_tags`, `_row_to_payload`, `detect_format` parameter matrix,
     malformed inputs
   - `tests/unit/test_storage_unit.py` (16) — CRUD, filter combinations,
     reset, return-list isolation, updated_at refresh
   - `tests/unit/test_models_unit.py` (28) — Pydantic constraints, enum
     validation, tag normalisation, partial updates, classification
     confidence bounds

8. **Measured coverage**: `pytest --cov=src` → **98% overall** (target ≥85%).
   Per-module: classifier 100%, models 100%, storage 100%, main 97%,
   routes 96%, importers 98%. Total: 148 tests · 7 uncovered lines out of 381.

9. **Wrote four documentation files** for four audiences, with **6 Mermaid
   diagrams across them**:
   - `README.md` — developer landing page (1 diagram: high-level flowchart)
   - `API_REFERENCE.md` — every endpoint, schema, curl example
   - `ARCHITECTURE.md` — 3 diagrams (system, single-ticket sequence,
     bulk-import sequence) plus design trade-offs table
   - `TESTING_GUIDE.md` — 1 diagram (test pyramid), benchmarks, manual
     smoke checklist
   - `HOWTORUN.md` — step-by-step run instructions (carries the same shape
     as HW1's so the course's "HOWTORUN.md" expectation is met)

10. **Verified locally** before reporting done:
   - `python -m pytest -v` → 148 passed
   - `python -m pytest --cov=src` → 98%
   - `python -m uvicorn src.main:app` boots cleanly with 12 routes

## Notable engineering decisions

- **Single error envelope** `{error, details[]}` is reused unchanged from
  HW1 — the bulk-import summary also embeds `details` per failed row so
  callers can deal with one shape.
- **Two-layer validation**: the importer normalises raw rows into flat
  dicts and the route hands them to Pydantic. This keeps file-format
  details out of the model layer and makes error messages uniform across
  CSV / JSON / XML.
- **Classifier as data, not code**: keyword tables live in module-level
  dicts so adding a new keyword is a one-line change. Confidence is the
  simplest monotonic function of unique-hit count that still feels
  defensible (`0.5 + 0.15 × hits`, capped at 0.95).
- **Auto-classify is opt-in** (`?auto_classify=true`). Manual values take
  precedence unless the caller passes `?override=true`. This matches the
  brief's "allow manual override" requirement explicitly.
- **Concurrency check exists** (`test_concurrent_creates_share_storage`
  spawns 20 threads through `TestClient`) — confirms the dict store is
  safe for the test's interleavings under CPython's GIL. A real
  multi-process deployment would need a different backend; this is
  documented in `ARCHITECTURE.md` §6.

## What is not claimed

- The classifier is keyword-based, not ML. It will not generalise to
  unseen phrasings outside its tables.
- The store is in-memory; restarting `uvicorn` wipes the world.
- This file is a transcript, not a screenshot of the Claude Code window.
