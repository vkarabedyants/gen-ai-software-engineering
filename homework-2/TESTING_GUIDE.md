# 🧪 Testing Guide

Audience: QA engineers and contributors who need to run, extend, and trust
this test suite.

## 1. Suite at a glance

```mermaid
flowchart TD
    subgraph PU[Pure unit · 152]
        PU1[classifier_unit · 19]
        PU2[classifier_math + logging · 11]
        PU3[importers_unit · 31]
        PU4[importers_edge · 14]
        PU5[storage_unit · 16]
        PU6[models_unit · 22]
        PU7[boundaries_unit · 14]
        PU8[temporal_unit · 6]
        PU9[error_contract_unit · 10]
        PU10[property + Hypothesis · 8]
    end
    subgraph U[API-driven unit · 39]
        U1[test_ticket_model · 9]
        U2[test_categorization · 14]
        U3[test_import_csv · 6]
        U4[test_import_json · 5]
        U5[test_import_xml · 5]
    end
    subgraph A[API surface · 11]
        A1[test_ticket_api]
    end
    subgraph I[Integration · 5]
        I1[full lifecycle]
        I2[bulk import + auto-classify]
        I3[concurrent creates]
        I4[combined filter]
        I5[import → classify → filter]
    end
    subgraph P[Performance · 5]
        P1[throughput]
        P2[list]
        P3[filter]
        P4[classifier]
        P5[bulk import]
    end
    PU --> U --> A --> I --> P
```

Total: **212 tests · 99% line coverage** (`src/` total). Target was ≥85%.

- 60 API-level tests (drive the FastAPI app through `TestClient`)
- 152 unit tests under `tests/unit/` covering:
  - direct component exercises (classifier, importers, storage, models)
  - exact boundary-value tests (1/200 chars subject, 10/2000 description, 64 customer_id)
  - **Hypothesis property-based** tests for classifier robustness, parser
    invariants, and `_split_tags` idempotency
  - exact confidence-math assertions (0.5/0.65/0.80/0.95) + `caplog`-asserted
    classifier logging
  - encoding edges: UTF-8 BOM in CSV, unicode/emoji across all three formats,
    CRLF + mixed line endings, header-only CSV, empty JSON list, empty XML root
  - mixed valid+invalid in one batch, empty upload, unknown extension
  - temporal invariants (`created_at ≤ updated_at`, `resolved_at` only on
    `status=resolved`, `resolved_at` not overwritten by unrelated PUTs)
  - error envelope contract verifier — every 4xx response and every
    per-row import failure has the documented `{error, details[]}` shape.

## 2. How to run

```bash
cd homework-2
pip install -r requirements.txt

# everything
python -m pytest -v

# just one slice
python -m pytest tests/test_categorization.py -v
python -m pytest -k import_xml -v

# with coverage
python -m pytest --cov=src --cov-report=term
python -m pytest --cov=src --cov-report=html
# open htmlcov/index.html
```

Run in Docker:

```bash
docker build -t hw2-support-api:local .
docker run --rm hw2-support-api:local python -m pytest -v
```

## 3. Sample data

| Path | Rows | Purpose |
|------|------|---------|
| `fixtures/sample_tickets.csv`  | 50  | Happy-path CSV import test + smoke |
| `fixtures/sample_tickets.json` | 20  | Happy-path JSON import |
| `fixtures/sample_tickets.xml`  | 30  | Happy-path XML import |
| `fixtures/invalid_tickets.csv` | 4   | Rows that fail Pydantic validation |
| `fixtures/invalid_tickets.json`| 2   | Same idea, JSON |
| `fixtures/invalid_tickets.xml` | 1   | Same idea, XML |
| `fixtures/malformed.csv`       | —   | Broken file (parse error path) |
| `fixtures/malformed.json`      | —   | Broken JSON |
| `fixtures/malformed.xml`       | —   | Broken XML |

Regenerate deterministically:

```bash
python fixtures/generate.py
```

The PRNG is seeded with `20260525` so all rows reproduce byte-for-byte.

## 4. Coverage results (latest run, host)

```
Name                     Stmts   Miss  Cover
--------------------------------------------
src/__init__.py              0      0   100%
src/classifier.py           49      0   100%
src/importers.py            83      2    98%
src/main.py                 29      1    97%
src/models.py               77      0   100%
src/routes/__init__.py       0      0   100%
src/routes/tickets.py      107      1    99%
src/storage.py              36      0   100%
--------------------------------------------
TOTAL                      381      4    99%
```

A screenshot of this output is at
[`docs/screenshots/test_coverage.png`](docs/screenshots/test_coverage.png).

## 5. Performance benchmarks

These are soft floors — they catch O(n²) regressions, not micro-optimisation.

| Test | Workload | Budget |
|------|----------|--------|
| `test_create_throughput` | 200 sequential `POST /tickets` | < 10 s |
| `test_list_after_many_creates` | `GET /tickets` over 200 records | < 2 s |
| `test_filter_is_indexed_or_acceptable` | filtered list over 200 records | < 1 s |
| `test_classify_throughput` | 2000 `classify(...)` calls | < 2 s |
| `test_bulk_import_csv_under_budget` | 50-row CSV `/tickets/import` | < 3 s |

On a typical developer laptop the actual numbers are roughly an order of
magnitude under each budget.

## 6. Manual smoke checklist

Use this before merging anything that touches `src/routes/tickets.py`,
`src/importers.py`, or `src/classifier.py`:

- [ ] `python -m pytest -v` — 212 passed
- [ ] `python -m pytest --cov=src` shows TOTAL ≥ 85%
- [ ] `python -m uvicorn src.main:app --port 8000` boots cleanly
- [ ] Swagger UI at `/docs` lists 12 routes (health + 8 ticket routes + …)
- [ ] `POST /tickets` with a minimal body returns 201
- [ ] `POST /tickets/import` with `fixtures/sample_tickets.csv` returns
      `total=50, successful=50`
- [ ] `POST /tickets/import` with `fixtures/malformed.json` returns 400
      with `{"error": "Malformed file", ...}`
- [ ] `POST /tickets/{id}/auto-classify` returns a `classification` block
      with `confidence` in `[0,1]`
- [ ] `PUT /tickets/{id}` with `{"status":"resolved"}` populates `resolved_at`
- [ ] `DELETE /tickets/{id}` returns 204; the same GET then returns 404

## 7. Writing new tests

- Reuse `tests.conftest.make_ticket_payload(**overrides)` for valid bodies.
- Use the `client` fixture — it resets `store` per-test, so tests are
  independent and order-agnostic.
- Importer tests should drive through the API (`POST /tickets/import`),
  not call `parse_*` directly, so we keep API-level coverage.
- For new error shapes, assert both HTTP status **and** the field set in
  `body["details"]` — the unified envelope is part of the contract.
