# Bug Context — 001 (splitwise-lite)

This file is the **pre-pipeline source of record**. It documents the seeded
defects and preserves the exact *buggy* code so every downstream artifact
(research → verification → plan → fix → security → tests) can be checked
against a fixed before-state even though the committed `src/` is the
post-pipeline fixed version.

> Reproduction of the before-state: the snippets below are the code as it
> existed **before** the pipeline ran. The committed `src/` is the **after**.

## Seeded defects

| ID | Type | File (pre-fix) | Symptom |
|----|------|----------------|---------|
| BUG-1 | Logic / money | `src/ledger/calculator.py` | Even split drops remainder cents; shares do not sum to the total |
| BUG-2 | Crash / edge | `src/ledger/calculator.py` | `largest_debtor({})` raises `ValueError` on empty input |
| SEC-1 | Security (code injection) | `src/ledger/parser.py` | `parse_amount` uses `eval()` on user input → arbitrary code execution |

## Pre-fix source (before-state)

### `src/ledger/calculator.py` (before)
```python
def split_evenly(total_cents, n):
    # BUG-1: integer floor on every share drops the remainder cents,
    # so sum(shares) < total_cents whenever total_cents % n != 0.
    share = total_cents // n
    return [share] * n


def largest_debtor(net_balances):
    # BUG-2: min() over an empty mapping raises ValueError.
    return min(net_balances, key=net_balances.get)
```

### `src/ledger/parser.py` (before)
```python
def parse_amount(text):
    # SEC-1: eval() on untrusted input is arbitrary code execution. Intended to
    # "support expressions like 10+5" but accepts e.g.
    #   __import__('os').system('rm -rf ~')
    return int(eval(text) * 100)
```

## Expected after-state (acceptance)

- BUG-1: `sum(split_evenly(total, n)) == total` for all valid inputs; shares
  differ by at most one cent.
- BUG-2: `largest_debtor({})` returns `None`.
- SEC-1: `parse_amount` never evaluates input; non-numeric/expression input
  raises `ValueError`; the classic injection payload has no side effect.

## How to run (before & after)

```bash
cd homework-4
python -m pytest -q          # after-state: all green
python -m ledger.cli split 10.00 3   # 3.34, 3.33, 3.33  sum=10.00 total=10.00
```
