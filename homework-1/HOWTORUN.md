# ▶️ How to Run the application

## 1. Prerequisites

- **Python 3.10+** (tested with 3.14)
- `pip` available on PATH

No database, no external services required — the API uses in-memory storage.

## 2. Install dependencies

From inside `homework-1/`:

```bash
# (optional but recommended) create a virtual environment
python -m venv .venv
# activate it:
#   Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
#   Windows (cmd):
.\.venv\Scripts\activate.bat
#   macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

## 3. Run the server

```bash
# from the homework-1/ directory
python -m uvicorn src.main:app --reload --port 8000
```

The API will be available at:

- API root → http://localhost:8000
- Swagger UI → http://localhost:8000/docs
- ReDoc → http://localhost:8000/redoc
- Health → http://localhost:8000/health

You can also use the helper scripts in `demo/`:

```bash
# Windows
demo\run.bat

# macOS / Linux
bash demo/run.sh
```

### Or run via Docker

```bash
# from the homework-1/ directory
docker build -t hw1-banking-api:local .
docker run --rm -p 8000:8000 hw1-banking-api:local

# in another terminal: run the test suite inside the same image
docker run --rm hw1-banking-api:local python -m pytest -v
```

## 4. Test the API

### Option A — curl one-liners

```bash
# create a deposit
curl -X POST http://localhost:8000/transactions \
  -H "Content-Type: application/json" \
  -d '{"toAccount":"ACC-12345","amount":1000,"currency":"USD","type":"deposit"}'

# create a transfer
curl -X POST http://localhost:8000/transactions \
  -H "Content-Type: application/json" \
  -d '{"fromAccount":"ACC-12345","toAccount":"ACC-67890","amount":100.50,"currency":"USD","type":"transfer"}'

# list, filter, get one
curl http://localhost:8000/transactions
curl "http://localhost:8000/transactions?accountId=ACC-12345&type=transfer"
curl http://localhost:8000/transactions/<id>

# balance
curl http://localhost:8000/accounts/ACC-12345/balance

# CSV export
curl -o transactions.csv "http://localhost:8000/transactions/export?format=csv"
```

### Option B — VS Code REST Client

Open `demo/sample-requests.http` in VS Code with the
**REST Client** extension installed and click **Send Request** above each
block. Variables at the top of the file let you reuse a `${baseUrl}`.

### Option C — Swagger UI

Open http://localhost:8000/docs in a browser. You can fill in request bodies
and execute every endpoint directly from the page.

### Option D — Seed with sample data

`demo/sample-data.json` contains a small set of seed transactions. To load
them all into a freshly started server, run from the `homework-1/` directory:

```bash
# POSIX
for tx in $(jq -c '.[]' demo/sample-data.json); do
  curl -s -X POST http://localhost:8000/transactions \
    -H "Content-Type: application/json" -d "$tx"
  echo
done
```

```powershell
# Windows PowerShell
$payloads = Get-Content demo\sample-data.json | ConvertFrom-Json
foreach ($p in $payloads) {
  $body = $p | ConvertTo-Json -Compress
  Invoke-RestMethod -Method Post -Uri http://localhost:8000/transactions `
    -ContentType "application/json" -Body $body
}
```

## 5. Run the test suite

From inside `homework-1/`:

```bash
python -m pytest -v
```

Expected output ends with `44 passed`.

## 6. Verify the rate limiter

Default limit is **100 requests / minute per IP**. The 101st call within the
same minute returns HTTP 429:

```bash
for i in $(seq 1 110); do
  curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/health
done | sort | uniq -c
# expected: ~100x 200 and ~10x 429
```

## 7. Stopping

`Ctrl+C` in the terminal running uvicorn shuts the server down. All in-memory
transactions are discarded on restart — this is intentional for the homework.
