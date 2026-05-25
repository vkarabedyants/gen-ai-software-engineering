# 🏗 Architecture

Audience: technical leads and senior engineers reviewing the design.

## 1. Goals & non-goals

**Goals**
- Provide a single REST entry-point for support tickets backed by an
  in-memory store (homework constraint).
- Accept tickets one-by-one or in bulk from CSV / JSON / XML.
- Auto-classify `category` and `priority` from free text so triage doesn't
  block on humans.
- Be testable: any caller can replay the entire flow in a single process.

**Non-goals**
- Persistence, multi-tenant auth, retries, queues. None of these are part
  of the homework brief; the in-memory store is deliberate.
- Heavy ML — the classifier is a keyword scorer, not an LLM call.

## 2. High-level diagram

```mermaid
flowchart LR
    subgraph Client[Clients]
        SW[Swagger UI]
        CURL[curl / SDK]
        FILES[CSV / JSON / XML files]
    end
    subgraph FastAPI[FastAPI app]
        MAIN[main.py<br/>error handlers]
        R[routes/tickets.py<br/>orchestration]
        I[importers.py<br/>parsers]
        C[classifier.py<br/>scoring]
        S[storage.py<br/>dict store]
        M[models.py<br/>Pydantic v2]
    end
    SW & CURL -->|HTTP| MAIN --> R
    FILES -->|multipart| R
    R --> I
    R --> C
    R --> S
    R <--> M
```

## 3. Components

### `src/models.py`
Pydantic v2 models and three enums (`Category`, `Priority`, `Status`, plus
`Source` / `DeviceType`). Constraints (`min_length=10` on `description`,
RFC email validation, `extra="forbid"` to reject typos) live here so they
work uniformly whether the input came from a JSON body, a CSV row, or an
XML element.

### `src/storage.py`
`TicketStore` is a thin wrapper over `dict[UUID, Ticket]`. Exposes
`add / get / all / delete / update / filter / reset`. Singleton `store`
is module-level; the test fixture calls `store.reset()` between tests so
each test sees an empty world.

### `src/importers.py`
`parse_csv`, `parse_json`, `parse_xml` return *plain dicts* in the
`TicketCreate` shape. The route layer feeds those dicts to Pydantic, so
validation errors are uniform regardless of source format. `ImportParseError`
distinguishes "couldn't parse the file at all" (→ HTTP 400) from
"file parsed but row N failed validation" (→ summary row).

### `src/classifier.py`
Compiled regex lookup over keyword tables for each category/priority.
Confidence is `min(0.5 + 0.15 × unique_keyword_hits, 0.95)`. The function
returns a `Classification` Pydantic model so the JSON shape matches the API
schema. A `logging` call records every decision so any future analytics
work just needs a log shipper.

### `src/routes/tickets.py`
Orchestrates everything: HTTP plumbing, decides whether to auto-classify on
create, normalises Pydantic and ad-hoc errors into the shared `{error,
details}` envelope, returns the import summary.

### `src/main.py`
App factory + two exception handlers (`RequestValidationError` and
`StarletteHTTPException`) that produce the same response shape regardless
of source. Health probe is here too because it's outside the tickets domain.

## 4. Data flow — single ticket with auto-classify

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant R as routes/tickets.py
    participant M as models.py (Pydantic)
    participant CL as classifier.py
    participant S as storage.py

    C->>R: POST /tickets?auto_classify=true (JSON body)
    R->>M: TicketCreate(**body)
    alt valid
        M-->>R: TicketCreate instance
        R->>R: Ticket(**payload.model_dump())
        R->>CL: classify(subject, description)
        CL-->>R: Classification(...)
        R->>R: ticket.classification = cls; fill category/priority if None
        R->>S: store.add(ticket)
        S-->>R: ticket
        R-->>C: 201 Ticket(...)
    else invalid
        M-->>R: ValidationError
        R-->>C: 400 {error, details[]}
    end
```

## 5. Data flow — bulk import

```mermaid
sequenceDiagram
    participant C as Client
    participant R as routes/tickets.py
    participant I as importers.py
    participant M as models.py
    participant CL as classifier.py
    participant S as storage.py

    C->>R: POST /tickets/import (multipart file)
    R->>I: detect_format + parse_{csv,json,xml}
    alt malformed
        I-->>R: ImportParseError
        R-->>C: 400 {error, details}
    else parsed
        I-->>R: list[dict]
        loop each row
            R->>M: TicketCreate(**row)
            alt valid
                M-->>R: instance
                opt auto_classify=true
                    R->>CL: classify(...)
                end
                R->>S: store.add(ticket)
                R->>R: successful++
            else invalid
                M-->>R: ValidationError
                R->>R: failures.append(...)
            end
        end
        R-->>C: 200 ImportSummary{total, successful, failed, failures, created_ids}
    end
```

## 6. Design decisions and trade-offs

| Decision | Why | Trade-off |
|----------|-----|-----------|
| In-memory store | Homework constraint, easier tests | No persistence; state lost on restart |
| Pydantic v2 across boundaries | Free validation + uniform error shape | A little extra import cost; trivial here |
| Classifier as regex, not LLM | Deterministic, fast (<2 ms / ticket), no external deps | Lower recall on novel phrasings; the spec uses keyword rules anyway |
| Confidence formula `0.5 + 0.15×hits` (capped 0.95) | Cheap, monotonic, easy to test | Not calibrated probability — purely a heuristic |
| Auto-classify is opt-in (`?auto_classify=true`) | Lets callers manage cost/decision separately | Two code paths to keep in sync |
| Manual values dominate by default; `override=true` forces classifier wins | Respects human judgement | Less convenient if you wanted the classifier to always win |
| Returning `ImportSummary` (HTTP 200) when *some* rows failed | Lets clients reconcile per-row | A strict "all-or-nothing" mode could be added later |
| Single error envelope `{error, details[]}` | One contract everywhere | Forced an extra `StarletteHTTPException` handler |

## 7. Security & operational notes

- **Input validation** happens in two layers: Pydantic field constraints and
  cross-field rules (e.g. status→resolved_at). `extra="forbid"` blocks
  unexpected fields, killing a class of typo bugs.
- **Email** is validated by `pydantic[email]` (`email-validator`); the
  installer is pinned in `requirements.txt`.
- **XML** uses Python's `xml.etree.ElementTree`. The current API does not
  resolve external entities, so XXE is not a concern, but if it ever does,
  switch to `defusedxml`.
- **Logging**: classifier emits one INFO line per decision. Wire it to a
  structured log shipper to feed downstream analytics.
- **Performance**: covered by `tests/test_performance.py` with soft budgets
  (200 creates < 10 s, 2000 classifications < 2 s, 50-row CSV import < 3 s).

## 8. Where to extend

1. **Persistence**: swap `TicketStore` for a SQLAlchemy session — the
   interface is small.
2. **Stronger classifier**: replace `classify()` with an LLM call; the
   return type (`Classification`) is the integration point.
3. **Auth**: add a dependency that injects `current_user`, scope tickets to
   `customer_id`.
4. **Webhooks**: add an outbound dispatcher in `_create_ticket` to publish
   `ticket.created` events.
