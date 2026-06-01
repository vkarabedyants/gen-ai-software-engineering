# ▶️ How to Run

## Prerequisites

- Python 3.10+ (tested on 3.14 host and 3.12 in Docker)
- `pip`
- For a **live** agentic run only: the [Claude Code](https://claude.com/claude-code)
  CLI (`claude`) on PATH + an Anthropic API key. The offline check needs neither.

## 1. Install test dependencies

```bash
cd homework-4
pip install -r requirements.txt
```

The sample app itself is **dependency-free** (standard library only); the
requirements are just `pytest` + `pytest-cov` used by the Unit Test Generator.

## 2. Run the pipeline (one command)

Pick whichever entry point suits your shell — all three do the same thing:

```bash
python run_pipeline.py        # cross-platform
./run-pipeline.sh             # POSIX
.\run-pipeline.ps1            # Windows PowerShell
npm run pipeline              # if you prefer npm
```

Default (**`--check`**) mode is offline and deterministic. It:
1. confirms every required agent (`agents/*.agent.md`) and skill exists,
2. confirms every pipeline artifact in `context/bugs/001/` is present, in run
   order,
3. runs the app test suite.

Expected tail:

```
PIPELINE CHECK: all stages, skills, artifacts present; tests green.
```

### Live agentic run (optional)

```bash
python run_pipeline.py --live      # or ./run-pipeline.sh --live, npm run pipeline:live
```

This invokes the `claude` CLI once per agent stage, **in order**, passing the
agent's `*.agent.md` as the system prompt and **auto-appending the skill** the
agent declares in its frontmatter, then runs the tests. Requires `claude` +
`ANTHROPIC_API_KEY`. If `claude` is not found the runner exits with a clear
message and you can fall back to `--check`.

## 3. Run just the tests

```bash
python -m pytest -q                       # 56 passed
python -m pytest --cov=ledger --cov-report=term   # 100% on the app package
```

## 4. See the app and the fixes by hand

```bash
# BUG-1 fixed: shares now reconcile to the total
python -m ledger.cli split 10.00 3
#   3.34, 3.33, 3.33
#   sum=10.00 total=10.00

# SEC-1 fixed: injection payload is rejected, nothing executes
python -m ledger.cli parse "__import__('os').system('echo pwned')"
#   error: invalid amount: "__import__('os').system('echo pwned')"

# BUG-2 fixed: empty balances no longer crash
python -c "import sys; sys.path.insert(0,'src'); from ledger.calculator import largest_debtor; print(largest_debtor({}))"
#   None
```

## 5. Docker (optional, reproducible)

```bash
docker build -t hw4-pipeline:local .
docker run --rm hw4-pipeline:local            # runs the pipeline check + tests
```

## Where to look

- Agents: [`agents/`](agents/) — model choice is in each file's frontmatter.
- Skills: [`skills/`](skills/).
- Pipeline outputs: [`context/bugs/001/`](context/bugs/001/).
- Screenshots: [`docs/screenshots/`](docs/screenshots/).
