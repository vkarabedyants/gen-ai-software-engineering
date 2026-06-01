# Implementation Plan — Bug 001

> Produced by the **Bug Planner** from `verified-research.md` (Q4 VERIFIED).
> The Bug Fixer executes this plan exactly. Test command after every change:
> `python -m pytest -q`.

## Change 1 — BUG-1: distribute remainder cents (`src/ledger/calculator.py`)

**Function:** `split_evenly`

**Before**
```python
def split_evenly(total_cents, n):
    share = total_cents // n
    return [share] * n
```

**After**
```python
def split_evenly(total_cents: int, n: int) -> List[int]:
    if not isinstance(total_cents, int) or isinstance(total_cents, bool):
        raise TypeError("total_cents must be an int number of cents")
    if n <= 0:
        raise ValueError("n must be a positive integer")
    base = total_cents // n
    remainder = total_cents - base * n
    return [base + (1 if i < remainder else 0) for i in range(n)]
```
**Rationale:** the first `remainder` recipients absorb one extra cent so
`sum(shares) == total_cents` exactly. Added input guards (positive `n`, integer
cents) to harden the money path.

## Change 2 — BUG-2: handle empty balances (`src/ledger/calculator.py`)

**Function:** `largest_debtor`

**Before**
```python
def largest_debtor(net_balances):
    return min(net_balances, key=net_balances.get)
```
**After**
```python
def largest_debtor(net_balances: Dict[str, int]) -> Optional[str]:
    if not net_balances:
        return None
    return min(net_balances, key=net_balances.get)
```
**Rationale:** empty input is a normal state (no expenses), not an error.

## Change 3 — SEC-1: remove eval, validate + Decimal (`src/ledger/parser.py`)

**Function:** `parse_amount`

**Before**
```python
def parse_amount(text):
    return int(eval(text) * 100)
```
**After**
```python
_AMOUNT_RE = re.compile(r"^[+-]?\d+(\.\d{1,2})?$")

def parse_amount(text: str) -> int:
    if not isinstance(text, str):
        raise TypeError("amount must be a string")
    cleaned = text.strip()
    if not _AMOUNT_RE.match(cleaned):
        raise ValueError(f"invalid amount: {text!r}")
    cents = (Decimal(cleaned) * 100).to_integral_value(rounding=ROUND_HALF_EVEN)
    return int(cents)
```
**Rationale:** no code is ever evaluated; only a strict decimal pattern is
accepted; rounding is explicit (`ROUND_HALF_EVEN`).

## Acceptance / test command

- Run `python -m pytest -q` after each change; all must pass.
- Expected behaviors:
  - `sum(split_evenly(t, n)) == t` for valid inputs.
  - `largest_debtor({}) is None`.
  - `parse_amount("__import__('os').system('x')")` raises `ValueError`.

## Traceability
- Change 1 → BUG-1 ; Change 2 → BUG-2 ; Change 3 → SEC-1.
