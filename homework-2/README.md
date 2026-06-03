# 🎧 Homework 2 — Intelligent Customer Support System

> **Student:** Victor
> **Date submitted:** 2026-05-25
> **AI tools used:** Claude Code (Anthropic) — Opus 4.7, 1M context

A FastAPI service that ingests customer support tickets from CSV, JSON, and
XML, validates them, and auto-classifies category + priority from free-text
content. All five tasks from the spec are implemented and verified end-to-end.

---

## ✨ What's implemented

| Task | Status | Where |
|------|--------|-------|
| 1 — Multi-format import API | ✅ | `src/routes/tickets.py`, `src/importers.py` |
| 2 — Auto-classification | ✅ | `src/classifier.py`, `POST /tickets/:id/auto-classify`, `?auto_classify=true` flag |
| 3 — Test suite | ✅ | `tests/` — **212 tests** (60 API + 152 unit incl. property-based), **99% coverage** (target >85%) |
| 4 — Multi-level docs | ✅ | This file + `API_REFERENCE.md`, `ARCHITECTURE.md`, `TESTING_GUIDE.md` |
| 5 — Integration + performance | ✅ | `tests/test_integration.py` (5), `tests/test_performance.py` (5) |

---

## 🧱 Architecture (high level)

```mermaid
flowchart LR
    subgraph Client
        UI[Swagger UI / curl / SDK]
    end
    subgraph API[FastAPI app]
        R[routes/tickets.py]
        I[importers.py<br/>CSV · JSON · XML]
        C[classifier.py<br/>keyword scoring]
        S[storage.py<br/>in-memory dict]
        M[models.py<br/>Pydantic v2]
    end
    UI -->|HTTP| R
    R -->|parse_*| I
    R -->|classify()| C
    R -->|CRUD| S
    R -->|TicketCreate / Update| M
    I -->|TicketCreate dicts| R
    C -->|Classification| R
```

More detail and trade-offs: see [`ARCHITECTURE.md`](ARCHITECTURE.md).

---

## 🚀 Quick start

```bash
cd homework-2
pip install -r requirements.txt
python -m uvicorn src.main:app --reload --port 8000
# open http://localhost:8000/docs
```

Full instructions, sample seeding, Docker recipe, and coverage commands are
in [`HOWTORUN.md`](HOWTORUN.md).

---

## 🗂 Project structure

```
homework-2/
├── README.md, HOWTORUN.md
├── API_REFERENCE.md, ARCHITECTURE.md, TESTING_GUIDE.md
├── Dockerfile, .dockerignore, .gitignore, requirements.txt
├── src/
│   ├── main.py            # app factory, error handlers
│   ├── models.py          # Pydantic models, enums, validators
│   ├── storage.py         # in-memory dict store
│   ├── classifier.py      # keyword-based auto-classifier
│   ├── importers.py       # CSV / JSON / XML parsers
│   └── routes/tickets.py
├── tests/                 # 212 tests (8 API + 9 unit files incl. property-based)
│   ├── factories.py       # single source for ticket payloads
│   └── unit/              # boundaries, property, math/log, edges, temporal, contract
├── fixtures/              # 50 CSV + 20 JSON + 30 XML + invalid + malformed
│   └── generate.py        # deterministic regenerator
└── docs/
    └── screenshots/       # coverage screenshot + Playwright captures
```

---

## 🧪 Tests and coverage

```bash
python -m pytest -v                       # 212 passed
python -m pytest --cov=src --cov-report=term  # TOTAL 99%
```

See [`TESTING_GUIDE.md`](TESTING_GUIDE.md) for the test pyramid, benchmarks,
manual checklist, and how to regenerate fixtures.

---

## 📚 API at a glance

| Method | Path | Purpose |
|--------|------|---------|
| `GET`    | `/health` | Liveness |
| `POST`   | `/tickets?auto_classify=true` | Create a ticket (optionally classify) |
| `POST`   | `/tickets/import?auto_classify=true` | Bulk import CSV / JSON / XML |
| `GET`    | `/tickets` | List + filter by `category`, `priority`, `status`, `customer_id`, `assigned_to` |
| `GET`    | `/tickets/{id}` | Fetch one |
| `PUT`    | `/tickets/{id}` | Partial update (auto-sets `resolved_at` when `status=resolved`) |
| `DELETE` | `/tickets/{id}` | Remove |
| `POST`   | `/tickets/{id}/auto-classify?override=true` | Run the classifier on an existing ticket |

Complete request/response examples and curl one-liners are in
[`API_REFERENCE.md`](API_REFERENCE.md).

---

## 🤖 How AI was used

Claude Code drove implementation end-to-end. The full prompt-by-prompt
transcript is in [`docs/ai-interactions.md`](docs/ai-interactions.md) and
serves as the textual stand-in for the "screenshot of AI tool interactions"
deliverable.

<div align="center">

*This project was completed as part of the AI-Assisted Development course.*

</div>
