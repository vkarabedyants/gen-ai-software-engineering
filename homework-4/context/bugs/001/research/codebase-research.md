# Codebase Research — Bug 001 (splitwise-lite)

> Produced by the **Bug Researcher** stage. Findings reference the pre-pipeline
> (buggy) source preserved in `context/bugs/001/bug-context.md`.

## Summary

Three defects in the ledger library: a money-reconciliation logic bug, an
empty-input crash, and a critical code-injection vulnerability in the amount
parser.

## Findings

### Claim 1 — BUG-1: even split loses remainder cents
- **Reference:** `src/ledger/calculator.py` — `split_evenly`, pre-fix lines 1–4
- **Snippet:**
  ```python
  def split_evenly(total_cents, n):
      share = total_cents // n
      return [share] * n
  ```
- **Root cause:** `total_cents // n` floors each share; the
  `total_cents % n` remainder cents are never distributed, so
  `sum(shares) < total_cents` whenever the total is not divisible by `n`
  (e.g. `split_evenly(100, 3)` → `[33, 33, 33]`, sum 99, **1 cent lost**).
- **Impact:** ledger fails to reconcile; money is silently destroyed.

### Claim 2 — BUG-2: largest_debtor crashes on empty input
- **Reference:** `src/ledger/calculator.py` — `largest_debtor`, pre-fix line 8
- **Snippet:**
  ```python
  def largest_debtor(net_balances):
      return min(net_balances, key=net_balances.get)
  ```
- **Root cause:** `min()` over an empty iterable raises `ValueError`. A ledger
  with no expenses produces `{}`, so any caller asking "who owes most?" crashes.
- **Impact:** unhandled exception on a normal empty state.

### Claim 3 — SEC-1: code injection in parse_amount
- **Reference:** `src/ledger/parser.py` — `parse_amount`, pre-fix line 4
- **Snippet:**
  ```python
  return int(eval(text) * 100)
  ```
- **Root cause:** `eval()` executes arbitrary Python from user input. Payloads
  like `__import__('os').system('...')` run with the app's privileges.
- **Impact:** **CRITICAL** remote/again local code execution; full compromise.

## Suggested fix direction (non-binding; for the Planner)
- BUG-1: distribute the remainder — first `remainder` people get +1 cent.
- BUG-2: return `None` for empty input.
- SEC-1: replace `eval` with strict decimal validation + `Decimal` parsing.

## References
- `src/ledger/calculator.py` (`split_evenly`, `largest_debtor`)
- `src/ledger/parser.py` (`parse_amount`)
- Before-state of record: `context/bugs/001/bug-context.md`
