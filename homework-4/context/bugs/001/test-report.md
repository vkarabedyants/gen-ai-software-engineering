# Test Report — Bug 001

> Produced by the **Unit Test Generator** using `skills/unit-tests-FIRST.md`.
> Tests target only the changed code referenced by `fix-summary.md`.

## 1. Scope

Changed files under test:
- `src/ledger/calculator.py` (`split_evenly`, `largest_debtor`, `balances`)
- `src/ledger/parser.py` (`parse_amount`, `format_cents`)
- `src/ledger/store.py` / `cli.py` (exercise the fixed functions end-to-end)

## 2. Generated Tests

| Test file | Source under test | # tests | Covers |
|-----------|-------------------|---------|--------|
| `tests/test_calculator.py` | `calculator.py` | 22 | BUG-1 reconciliation (parametrised + remainder), BUG-2 empty→None, balances, boundaries, `n<=0`, float reject |
| `tests/test_parser.py` | `parser.py` | 27 | SEC-1 injection/abuse rejected (parametrised payloads + no-side-effect), valid decimals, formatting, round-trip, type errors |
| `tests/test_store.py` | `store.py` | 5 | ledger nets to zero, multi-expense, input guards, empty ledger |
| `tests/test_cli.py` | `cli.py` | 5 | split reconciles, parse, injection rejected, unknown cmd, help |

## 3. FIRST Self-Check

- **F (Fast):** pure functions, no I/O/network; full suite runs in < 1 s.
- **I (Independent):** no shared mutable state; each test builds its own inputs;
  the one filesystem test uses `tmp_path`.
- **R (Repeatable):** no clock/locale/timezone/random dependence; deterministic.
- **S (Self-validating):** every test has explicit `assert`s; pass/fail is
  unambiguous.
- **T (Timely):** tests written against the just-changed files only; mapped 1:1
  to changed sources.

## 4. Run Result

```
$ python -m pytest -q
........................................................                 [100%]
56 passed in 0.30s
```

Coverage of the app package:

```
Name                       Stmts   Miss  Cover
----------------------------------------------
src/ledger/__init__.py         1      0   100%
src/ledger/calculator.py      17      0   100%
src/ledger/cli.py             27      0   100%
src/ledger/parser.py          17      0   100%
src/ledger/store.py           28      0   100%
----------------------------------------------
TOTAL                         90      0   100%
```

## 5. References

- `context/bugs/001/fix-summary.md` (changed files)
- Abuse test proving SEC-1 closed: `tests/test_parser.py::test_parse_amount_injection_has_no_side_effect`
- Reconciliation invariant: `tests/test_calculator.py::test_split_sums_to_total`
