# Fix Summary — Bug 001

> Produced by the **Bug Fixer**, executing `implementation-plan.md` exactly.
> Test command after each change: `python -m pytest -q`.

## Changes Made

| # | File | Location | Before → After | Test result |
|---|------|----------|----------------|-------------|
| 1 | `src/ledger/calculator.py` | `split_evenly` | floor-only share `[share]*n` → distribute remainder, +guards | `pytest -q` → pass |
| 2 | `src/ledger/calculator.py` | `largest_debtor` | `min(...)` on empty raised → return `None` when empty | `pytest -q` → pass |
| 3 | `src/ledger/parser.py` | `parse_amount` | `eval(text)` → regex-validated `Decimal` parse, no eval | `pytest -q` → pass |

## Overall Status

**All changes applied.** Final run: `56 passed`. Working tree is runnable.

Note: the test count reflects the suite after the Unit Test Generator stage
also added tests; the Bug Fixer's own post-change runs were green at each step.

## Manual Verification

```bash
cd homework-4
python -m pytest -q

# BUG-1 reconciliation
python -m ledger.cli split 10.00 3
# -> 3.34, 3.33, 3.33   sum=10.00 total=10.00

# SEC-1 injection is now rejected (no code runs)
python -m ledger.cli parse "__import__('os').system('echo pwned')"
# -> error: invalid amount: "__import__('os').system('echo pwned')"

# BUG-2 empty balances (via Python)
python -c "import sys; sys.path.insert(0,'src'); from ledger.calculator import largest_debtor; print(largest_debtor({}))"
# -> None
```

## References

- Plan: `context/bugs/001/implementation-plan.md` (Changes 1–3)
- Changed files: `src/ledger/calculator.py`, `src/ledger/parser.py`
