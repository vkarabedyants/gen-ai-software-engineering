# Screenshots

Captured automatically via Playwright MCP against a live `uvicorn` server
(`http://localhost:8000/docs`) and against an HTML-rendered terminal for the
output-style images. All response bodies shown are real, produced by the
running app.

| File | What it shows |
|------|---------------|
| `01-swagger-ui.png` | Swagger UI landing — every endpoint visible (`/health`, `/transactions`, `/transactions/export`, `/transactions/{tx_id}`, `/accounts/{account_id}/balance`). |
| `02-post-transaction-201.png` | `POST /transactions` (deposit) executed via Swagger Try-it-out — HTTP 201 response. |
| `03-balance-849-25.png` | `GET /accounts/ACC-12345/balance` → `{"USD": 849.25}` after `1000 − 100.50 − 50.25`. |
| `04-validation-error-400.png` | `POST /transactions` with bad amount, currency, and account — single 400 response listing all three errors. |
| `05-filter-combined.png` | `GET /transactions?accountId=ACC-12345&type=transfer` — combined filter returning the only matching tx. |
| `06-csv-export.png` | `GET /transactions/export?format=csv` — `200 OK`, `content-type: text/csv`, `Content-Disposition: attachment`. |
| `07-api-running.png` | uvicorn startup banner + request log (rendered in a terminal-style frame). |
| `08-pytest-44-passed.png` | `python -m pytest -v` — 44/44 PASSED, on host Windows / Python 3.14. |
| `09-docker-44-passed.png` | `docker build` + `docker run … pytest` — 44/44 PASSED inside `python:3.12-slim`. |

The `_terminals/` folder holds the small HTML templates used to render
`07/08/09` and is not part of the deliverable.

The "AI tool interactions" deliverable is provided as a text transcript at
[`../ai-interactions.md`](../ai-interactions.md) instead of a screen grab of
the Claude Code window.
