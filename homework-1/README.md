# 🏦 Homework 1: Banking Transactions API

> **Student Name**: Victor
> **Date Submitted**: 2026-05-25
> **AI Tools Used**: Claude Code (Anthropic) — Opus 4.7 (1M context)

---

## 📋 Project Overview

A minimal REST API for banking transactions built with **Python 3 + FastAPI**. It
covers all four tasks from the assignment:

- **Task 1 — Core API**: create, list, fetch transactions and read account balance
- **Task 2 — Validation**: ISO 4217 currency codes, `ACC-XXXXX` account format,
  positive amounts with at most 2 decimals, structured 400 responses
- **Task 3 — Filtering**: `GET /transactions` accepts `accountId`, `type`, `from`
  and `to` query parameters (combinable)
- **Task 4 — Extras (C + D)**:
  - **C**: `GET /transactions/export?format=csv` — CSV download
  - **D**: Rate limiting at 100 requests/minute per IP (returns HTTP 429)

In-memory storage only — no DB.

---

## 🧩 Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/health` | Liveness probe |
| `POST` | `/transactions` | Create a transaction |
| `GET`  | `/transactions` | List/filter transactions (`accountId`, `type`, `from`, `to`) |
| `GET`  | `/transactions/{id}` | Get one transaction |
| `GET`  | `/transactions/export?format=csv` | Export all transactions as CSV |
| `GET`  | `/accounts/{accountId}/balance` | Per-currency balance for an account |

Interactive Swagger UI is available at `http://localhost:8000/docs`.

---

## 🗂 Repository Layout

```
homework-1/
├── README.md              # this file
├── HOWTORUN.md            # quick-start instructions
├── requirements.txt       # pinned (lower-bound) deps
├── src/
│   ├── main.py            # FastAPI app factory + global error handlers + rate limiter
│   ├── models.py          # Pydantic models, enums, amount/currency/account validators
│   ├── validators.py      # ACC-XXXXX regex + ISO 4217 currency table
│   ├── storage.py         # In-memory TransactionStore (singleton `store`)
│   ├── balance.py         # Pure balance computation from transactions
│   └── routes/
│       ├── transactions.py
│       └── accounts.py
├── Dockerfile             # python:3.12-slim runtime
├── .dockerignore
├── tests/                 # 44 pytest tests
├── docs/screenshots/      # screenshots required by the assignment
└── demo/
    ├── run.bat            # Windows runner
    ├── run.sh             # POSIX runner
    ├── sample-requests.http   # REST Client (VS Code) script
    └── sample-data.json   # Seed payloads
```

---

## 🏗 Architecture Decisions

- **FastAPI + Pydantic v2** — chosen for declarative validation and free Swagger UI.
- **In-memory store** as a plain Python class; the singleton lives in `src/storage.py`.
- **Balance is derived**, not stored. `src/balance.py` walks transactions and
  produces `{currency: amount}` per account. This keeps the source of truth in
  one place: the transaction list.
- **Unified error shape**. Both Pydantic validation failures and explicitly
  raised `HTTPException`s come back as
  `{"error": "...", "details": [{"field": "...", "message": "..."}]}` so the
  client never has to deal with two payload formats.
- **Rate limiting** via `slowapi`. Default of `100/minute` is applied globally
  by middleware; the 429 response is wrapped through the same handler that
  flattens other HTTP errors.
- **Cross-field rules** (e.g. transfer needs two distinct accounts, deposit
  needs a `toAccount`, withdrawal needs a `fromAccount`) live in
  `src/routes/transactions.py` because they depend on `type`, which is a Pydantic
  enum already validated by then.

---

## ✅ Validation Rules

| Field | Rule |
|-------|------|
| `amount` | positive number, ≤ 2 decimal places |
| `currency` | ISO 4217 active code (USD, EUR, JPY, …) — case-insensitive on input, normalized to upper |
| `fromAccount`, `toAccount` | `ACC-` followed by ≥ 5 alphanumerics |
| `type` | `deposit` \| `withdrawal` \| `transfer` |
| transfer | requires both accounts, must differ |
| deposit | requires `toAccount` |
| withdrawal | requires `fromAccount` |

Example error response:

```json
{
  "error": "Validation failed",
  "details": [
    {"field": "amount", "message": "Amount must be a positive number"},
    {"field": "currency", "message": "Invalid currency code"}
  ]
}
```

---

## 🤖 How AI Was Used

A full turn-by-turn transcript of the prompts and what the assistant did in
response is in [`docs/ai-interactions.md`](docs/ai-interactions.md) — that file
is the textual stand-in for the "screenshot of AI tool interaction" deliverable.

Summary: Claude Code drove the implementation end-to-end:

1. **Scaffolding** — module layout, `requirements.txt`, FastAPI app factory.
2. **Pydantic models & validators** — including the ISO 4217 set and the
   `ACC-XXXXX` regex.
3. **Balance engine** — pure function on the transaction list, derived
   semantics for deposit/withdrawal/transfer.
4. **Rate limiting + error normalisation** — switched mid-task once the test
   run revealed double-wrapped `{"detail": {...}}` payloads; a single
   `StarletteHTTPException` handler now flattens them.
5. **Local verification** — ran the server on `127.0.0.1:8765`, fired curl
   smoke tests against every endpoint (happy paths and validation errors),
   confirmed CSV headers, balance math (`1000 − 100.50 − 50.25 = 849.25`),
   and a 100/min burst that produced HTTP 429s.

Screenshots of the AI-assisted workflow and the running API are in
[`docs/screenshots/`](docs/screenshots/).

---

## 🧪 Test Suite

44 pytest tests covering every endpoint, validation rule, filter, the CSV
export, and the rate limiter. Run from inside `homework-1/`:

```bash
pip install -r requirements.txt
python -m pytest -v
```

Verified to pass both on Windows / Python 3.14 (host) and Linux / Python 3.12
(inside the Docker image).

Layout:

| File | What it covers |
|------|----------------|
| `tests/test_transactions_core.py` | Task 1 — endpoints, model shape, balance math (single + multi-currency) |
| `tests/test_validation.py` | Task 2 — amount, currency, account regex, type, cross-field rules, error shape |
| `tests/test_filtering.py` | Task 3 — single and combined filters, date-only and full datetime |
| `tests/test_extras.py` | Task 4 — CSV export headers/content + rate limit 429 path |

## 🧪 Quick smoke test

```bash
# health
curl http://localhost:8000/health
# create a deposit
curl -X POST http://localhost:8000/transactions \
  -H "Content-Type: application/json" \
  -d '{"toAccount":"ACC-12345","amount":1000,"currency":"USD","type":"deposit"}'
# balance
curl http://localhost:8000/accounts/ACC-12345/balance
```

Full run instructions: see [HOWTORUN.md](HOWTORUN.md).

<div align="center">

*This project was completed as part of the AI-Assisted Development course.*

</div>
