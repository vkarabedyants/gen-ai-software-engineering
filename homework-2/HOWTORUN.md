# ▶️ How to Run the application

## 1. Prerequisites

- Python 3.10+ (tested with Python 3.14 on Windows and Python 3.12 in Docker)
- `pip`
- (optional) Docker 24+ if you prefer container-based runs

## 2. Install dependencies

```bash
cd homework-2
python -m venv .venv
# activate:
#   Windows PowerShell:
.\.venv\Scripts\Activate.ps1
#   Windows cmd:
.\.venv\Scripts\activate.bat
#   macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

## 3. Run the server

```bash
python -m uvicorn src.main:app --reload --port 8000
```

Endpoints:

- API root → http://localhost:8000
- Swagger UI → http://localhost:8000/docs
- ReDoc → http://localhost:8000/redoc
- Health → http://localhost:8000/health

Helper scripts:

```bash
# Windows
demo\run.bat
# POSIX
bash demo/run.sh
```

### Docker (alternative)

```bash
docker build -t hw2-support-api:local .
docker run --rm -p 8000:8000 hw2-support-api:local

# Run tests inside the same image:
docker run --rm hw2-support-api:local python -m pytest -v
```

## 4. Run the tests

```bash
python -m pytest -v                              # expect 148 passed
python -m pytest --cov=src --cov-report=term     # expect TOTAL ~98%
python -m pytest --cov=src --cov-report=html
# open htmlcov/index.html
```

## 5. Try the API

### A — Swagger UI (recommended)
Open http://localhost:8000/docs and use **Try it out** on each endpoint.

### B — curl one-liners

```bash
# Create one ticket
curl -X POST http://localhost:8000/tickets -H "Content-Type: application/json" -d '{
  "customer_id":"cust-001",
  "customer_email":"alice@example.com",
  "customer_name":"Alice",
  "subject":"Production down — critical",
  "description":"Production is down, this is a critical security issue blocking everyone."
}'

# Auto-classify on create
curl -X POST "http://localhost:8000/tickets?auto_classify=true" -H "Content-Type: application/json" -d '{
  "customer_id":"cust-002",
  "customer_email":"bob@example.com",
  "customer_name":"Bob",
  "subject":"Login broken",
  "description":"I cant access my account since this morning, blocking my work."
}'

# Bulk import
curl -F "file=@fixtures/sample_tickets.csv" "http://localhost:8000/tickets/import?auto_classify=true"

# List + filter
curl "http://localhost:8000/tickets?category=billing_question&priority=urgent"

# Update
curl -X PUT http://localhost:8000/tickets/<id> -H "Content-Type: application/json" -d '{"status":"resolved"}'

# Delete
curl -X DELETE http://localhost:8000/tickets/<id>
```

### C — REST Client / VS Code

Open `demo/sample-requests.http` and click **Send Request** above each block.

### D — Sample data

`fixtures/` ships with:

- `sample_tickets.csv` — 50 tickets
- `sample_tickets.json` — 20 tickets
- `sample_tickets.xml` — 30 tickets
- `invalid_tickets.*` — well-formed files with rows that fail validation
- `malformed.*` — broken files (parse errors)

Re-generate them with `python fixtures/generate.py` (deterministic seed).

## 6. Stopping

`Ctrl+C` in the uvicorn terminal. State is in-memory, so all tickets are
discarded between runs (intentional for the homework).
