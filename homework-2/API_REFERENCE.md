# 📡 API Reference

Base URL: `http://localhost:8000`

All endpoints accept and return `application/json` unless stated otherwise.
Errors share a single envelope:

```json
{
  "error": "Validation failed",
  "details": [
    {"field": "customer_email", "message": "value is not a valid email address"}
  ]
}
```

---

## Endpoints summary

| # | Method | Path | Purpose |
|---|--------|------|---------|
| 1 | `GET` | `/health` | Liveness probe |
| 2 | `POST` | `/tickets` | Create a single ticket |
| 3 | `POST` | `/tickets/import` | Bulk import CSV / JSON / XML |
| 4 | `GET` | `/tickets` | List tickets with optional filters |
| 5 | `GET` | `/tickets/{id}` | Fetch one ticket |
| 6 | `PUT` | `/tickets/{id}` | Partial update |
| 7 | `DELETE` | `/tickets/{id}` | Remove a ticket |
| 8 | `POST` | `/tickets/{id}/auto-classify` | Run the classifier on an existing ticket |

---

## 1) `GET /health`

```bash
curl http://localhost:8000/health
```

```json
{"status": "ok"}
```

---

## 2) `POST /tickets`

Query parameters:
- `auto_classify` — `true` to populate `category` / `priority` from the
  classifier when the caller didn't supply them.

Body schema is `TicketCreate` (see *Data models*).

```bash
curl -X POST "http://localhost:8000/tickets?auto_classify=true" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "cust-001",
    "customer_email": "alice@example.com",
    "customer_name": "Alice",
    "subject": "Login broken after password reset",
    "description": "I cannot access my account since this morning, blocking my work."
  }'
```

Response: **HTTP 201**

```json
{
  "id": "9a2f5f8c-…",
  "customer_id": "cust-001",
  "customer_email": "alice@example.com",
  "customer_name": "Alice",
  "subject": "Login broken after password reset",
  "description": "I cannot access my account since this morning, blocking my work.",
  "category": "account_access",
  "priority": "medium",
  "status": "new",
  "created_at": "2026-05-25T11:00:00Z",
  "updated_at": "2026-05-25T11:00:00Z",
  "resolved_at": null,
  "assigned_to": null,
  "tags": [],
  "metadata": {"source": "api", "browser": null, "device_type": null},
  "classification": {
    "category": "account_access",
    "priority": "medium",
    "confidence": 0.65,
    "reasoning": "category=account_access matched keywords: cannot access, password; priority defaulted to 'medium'",
    "keywords_found": ["cannot access", "password"]
  }
}
```

---

## 3) `POST /tickets/import`

`multipart/form-data` with one file:

- `.csv` — flat rows; `tags` is a comma-separated string;
  metadata columns: `source`, `browser`, `device_type`.
- `.json` — top-level list (a single object is also accepted).
- `.xml` — `<tickets><ticket>…</ticket>…</tickets>` (or a single `<ticket>`).

Query parameters:
- `auto_classify=true` — run the classifier on every successfully created
  ticket.

```bash
curl -F "file=@fixtures/sample_tickets.csv" \
  "http://localhost:8000/tickets/import?auto_classify=true"
```

Response (HTTP 200):

```json
{
  "total": 50,
  "successful": 50,
  "failed": 0,
  "failures": [],
  "created_ids": ["…", "…"]
}
```

Failures look like:

```json
{
  "index": 3,
  "error": "Validation failed",
  "details": [
    {"field": "customer_email", "message": "value is not a valid email address"}
  ]
}
```

Top-level errors:
- **400** `Unknown file format` — filename doesn't end with `.csv/.json/.xml`
  and content-type doesn't indicate one.
- **400** `Malformed file` — the file failed to parse at all (e.g. broken JSON).

---

## 4) `GET /tickets`

Query parameters (all optional, combinable):
- `category` — one of `account_access | technical_issue | billing_question | feature_request | bug_report | other`
- `priority` — `urgent | high | medium | low`
- `status` — `new | in_progress | waiting_customer | resolved | closed`
- `customer_id`
- `assigned_to`

```bash
curl "http://localhost:8000/tickets?category=billing_question&priority=urgent"
```

Returns an array of full `Ticket` objects.

---

## 5) `GET /tickets/{id}`

```bash
curl http://localhost:8000/tickets/<uuid>
```

- **200** with the ticket
- **404** `{"error": "Ticket not found"}`

---

## 6) `PUT /tickets/{id}`

Partial update — any subset of `TicketUpdate` fields.

```bash
curl -X PUT http://localhost:8000/tickets/<uuid> \
  -H "Content-Type: application/json" \
  -d '{"status": "resolved", "assigned_to": "agent-42"}'
```

- Setting `status` to `resolved` automatically populates `resolved_at` if it
  was null.
- `updated_at` is refreshed on every successful PUT.
- **200** with the new ticket / **400** validation / **404** not found.

---

## 7) `DELETE /tickets/{id}`

```bash
curl -X DELETE http://localhost:8000/tickets/<uuid>
```

- **204 No Content**
- **404** if missing

---

## 8) `POST /tickets/{id}/auto-classify`

Query parameter:
- `override=true` — replace any manually-set `category`/`priority` with the
  classifier output. Default `false` keeps human choices.

```bash
curl -X POST http://localhost:8000/tickets/<uuid>/auto-classify?override=true
```

Response (HTTP 200): the full ticket with a `classification` block. Even
without `override`, `classification` is always recorded so reviewers can see
the model's opinion.

---

## Data models

### `TicketCreate` (request)

| Field | Type | Rules |
|-------|------|-------|
| `customer_id` | string | 1–64 chars |
| `customer_email` | email | RFC-compliant |
| `customer_name` | string | 1–120 chars |
| `subject` | string | 1–200 chars |
| `description` | string | 10–2000 chars |
| `category` | enum (optional) | account_access · technical_issue · billing_question · feature_request · bug_report · other |
| `priority` | enum (optional) | urgent · high · medium · low |
| `status` | enum | default `new` |
| `assigned_to` | string (nullable) | |
| `tags` | string[] | trimmed, empty entries dropped |
| `metadata` | object | `source` (default `api`), `browser?`, `device_type?` |

### `Classification` (returned, never sent by caller)

| Field | Type | Notes |
|-------|------|-------|
| `category` | enum | classifier output |
| `priority` | enum | classifier output |
| `confidence` | float 0..1 | `0.5 + 0.15 * unique_keyword_hits`, capped at 0.95 |
| `reasoning` | string | human-readable explanation |
| `keywords_found` | string[] | the actual matched substrings |

### `Ticket` (response)

Everything from `TicketCreate` plus `id` (UUID), `created_at`, `updated_at`,
`resolved_at` (nullable), and `classification` (nullable).
