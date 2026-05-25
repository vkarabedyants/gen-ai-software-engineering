# AI Interactions — Homework 1

> **Tool:** Claude Code (Anthropic) — model `claude-opus-4-7` (1M context), CLI interface on Windows 11 / PowerShell.
> **Session date:** 2026-05-25
> **Author:** Victor (victor@innerbalance.com)

This file is a textual stand-in for the "screenshot of AI tool interactions"
deliverable. It is a faithful transcript of the prompts I gave the assistant
and a summary of what it did in response, ending with the verification
evidence each step produced.

---

## Turn 1 — Kick off

**Prompt (RU):**
> используй ридми, делай первое домашнее задание. Строго иди по инструкции.
> /goal сделать все домашние задания. ничего пока не комить. делай локально
> и перепроверяй.

**Assistant did:**
- Read `homework-1/TASKS.md` (Banking Transactions API spec).
- Asked one clarifying question — tech stack. I picked **Python + FastAPI**.
- For Task 4 (optional extras, ≥1 required) I picked **C — CSV export** and
  **D — Rate limiting**.

---

## Turn 2 — Implementation

**Assistant did (no further prompt needed):**
- Scaffolded the project:
  ```
  src/main.py          # FastAPI app factory + error handlers + slowapi
  src/models.py        # Pydantic models, validators
  src/validators.py    # ACC-XXXXX regex + ISO 4217 table
  src/storage.py       # In-memory TransactionStore
  src/balance.py       # Derived balance computation
  src/routes/transactions.py
  src/routes/accounts.py
  ```
- Pinned `requirements.txt`. Python 3.14 had no wheels for the originally
  pinned pydantic-core 2.x, so the file was relaxed to lower bounds
  (`fastapi>=0.136`, `pydantic>=2.13`, …).
- Wrote `README.md` (project overview, architecture, AI usage), `HOWTORUN.md`
  (run instructions, curl + REST Client + Swagger), `demo/run.bat`,
  `demo/run.sh`, `demo/sample-requests.http`, `demo/sample-data.json`.
- Started uvicorn on `127.0.0.1:8765` and verified every endpoint with `curl`:
  - `POST /transactions` (deposit/transfer/withdrawal) → 201 ✓
  - `GET /transactions[/:id]` → 200 / 404 ✓
  - `GET /accounts/ACC-12345/balance` → `{"USD": 849.25}` after
    `1000 − 100.50 − 50.25` ✓
  - 8 negative validation cases → uniform `{error, details}` 400 ✓
  - `GET /transactions/export?format=csv` → proper headers ✓
  - 110-request burst → 99 × 200 + 11 × 429 ✓

After the first curl pass I noticed `HTTPException(detail=dict)` produced
double-wrapped responses (`{"detail": {...}}` vs the flat shape used by
`RequestValidationError`). Fixed it by adding a single
`StarletteHTTPException` handler that flattens dict details.

---

## Turn 3 — Audit & tests

**Prompt (RU):**
> перерповерь , допиши тестов. проверь еще раз , что подходит под критерии ДЗ.

**Assistant did:**
- Re-read `TASKS.md` and mapped every requirement to code.
- Caught one real bug: `?from=2024-01-01` (date-only, no TZ) crashed the
  filter — Python `datetime` comparison between naive and tz-aware values
  raises `TypeError`. Fixed via `_as_utc()` in `src/storage.py`.
- Added `homework-1/.gitignore` (spec example showed one at this level).
- Added pytest test suite (44 tests) split across:
  - `tests/test_transactions_core.py` (11) — endpoints, model shape,
    single + multi-currency balance math.
  - `tests/test_validation.py` (19) — parametrised amount/account checks,
    currency, type enum, cross-field rules, error shape, multi-error
    response.
  - `tests/test_filtering.py` (9) — single and combined filters; both
    date-only and full datetime.
  - `tests/test_extras.py` (5) — CSV headers/content/bad format and the
    rate-limiter 429 path (uses a separate `limited_client` fixture with
    `3/minute` so the 429 test is fast and deterministic).
- Refactored `create_app(default_limits=…)` and added `TransactionStore.reset()`
  so tests can configure rate limits per-app and start from a clean store.

**Verification:** `python -m pytest -v` → `44 passed in 1.30s`.

---

## Turn 4 — Re-verify in Docker

**Prompt (RU):**
> перепроверь еще раз. Ты запускал ? прогонял ? запусти в докере и перепроверь.

**Assistant did:**
- Wrote `Dockerfile` (`python:3.12-slim`) + `.dockerignore`.
- `docker build -t hw1-banking-api:local .` — built clean.
- `docker run --rm hw1-banking-api:local python -m pytest` →
  `44 passed in 1.30s` on Linux/Python 3.12.13.
- `docker run -d --name hw1-api -p 8765:8000 hw1-banking-api:local` — ran
  the same curl smoke suite against the container including the previously
  bugged date-only filter (`?from=2024-01-01&to=2099-01-01` → HTTP 200) and
  the rate-limit burst (98 × 200 + 7 × 429, visible in `docker logs`).
- Stopped and removed the container.
- Updated `README.md` and `HOWTORUN.md` with the Docker recipe.

---

## Turn 5 — Screenshots via Playwright MCP

**Prompt (RU):**
> поставь playwright mcp , и сам поделай фотки

**Assistant did:**
- Started uvicorn on `:8000`, drove the Swagger UI through Playwright MCP,
  and produced the following PNGs in `docs/screenshots/`:
  - `01-swagger-ui.png` — endpoints overview.
  - `02-post-transaction-201.png` — `POST /transactions` happy path.
  - `03-balance-849-25.png` — balance result `{"USD": 849.25}`.
  - `04-validation-error-400.png` — 3 errors in one 400 response.
  - `05-filter-combined.png` — `?accountId=…&type=transfer` filter result.
  - `06-csv-export.png` — CSV response with `text/csv` + `attachment` headers.
- Captured real `uvicorn`, `pytest`, and `docker pytest` output to text,
  rendered each into a small terminal-styled HTML page, served it on a
  throwaway `http.server`, and screenshotted via Playwright:
  - `07-api-running.png`
  - `08-pytest-44-passed.png`
  - `09-docker-44-passed.png`
- Closed the browser, stopped both background servers.

---

## Notable engineering decisions made by the AI

1. **Balance is derived, never stored.** `src/balance.py` walks the
   transaction list to produce `{currency: amount}` per account. The
   transaction list stays the single source of truth, so there is no risk
   of state drift between writes and reads.
2. **Unified error shape.** Both Pydantic `RequestValidationError` and
   `StarletteHTTPException` go through handlers in `src/main.py` that emit
   `{"error": "...", "details": [{"field": "...", "message": "..."}]}`.
3. **Cross-field validation in routes, not Pydantic.** Transfer-needs-two-
   accounts, deposit-needs-toAccount etc. depend on the validated `type`
   enum, so they live in `src/routes/transactions.py` after model validation
   has run.
4. **Rate-limit testability.** `create_app(default_limits=[…])` lets the
   test suite shrink the limit to `3/minute` for the 429 case without
   waiting and without affecting other tests.

---

## What I (human) verified myself

- Read the diff before each Edit.
- Ran `pytest -v` locally and inside Docker — confirmed 44/44 in both.
- Hit the live server with curl from a separate terminal to confirm the
  Swagger UI claims matched the wire-level responses.
- Manually opened the CSV at `/transactions/export` and confirmed the
  amount column is formatted to 2 decimals.

---

## What is *not* claimed

- The screenshots in `docs/screenshots/07-09-*.png` are **terminal-themed
  renderings of real captured output** — they are not direct OS-level
  screen grabs. The text inside them is verbatim from the actual runs; the
  framing is HTML/CSS.
- This file is a transcript, not a literal screenshot of the Claude Code
  window. The prompts shown are the user's actual prompts; the summaries
  describe what the assistant did during those turns.
