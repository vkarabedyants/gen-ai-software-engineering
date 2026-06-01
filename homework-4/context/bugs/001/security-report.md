# Security Report — Bug 001

> Produced by the **Security Vulnerabilities Verifier** (report only, no code
> edits). Scope: files changed per `fix-summary.md` —
> `src/ledger/calculator.py`, `src/ledger/parser.py`.

## Findings

| ID | Severity | File:line | Description | Remediation / status |
|----|----------|-----------|-------------|----------------------|
| F-1 | **CRITICAL** (resolved) | `src/ledger/parser.py` `parse_amount` | Pre-fix code called `eval()` on untrusted input → arbitrary code execution (SEC-1). | **Resolved.** New code matches `^[+-]?\d+(\.\d{1,2})?$` then parses with `Decimal`; no `eval`/`exec`. Verified by reading the committed function and by abuse test `test_parser.py::test_parse_amount_injection_has_no_side_effect`. |
| F-2 | INFO | `src/ledger/parser.py` | Input length is unbounded in principle. | Low risk (regex rejects non-numeric immediately, no catastrophic backtracking — pattern is linear). Optional: cap input length at the CLI boundary. |
| F-3 | INFO | `src/ledger/calculator.py` | Money is integer cents throughout; no float introduced by the fix. | No action — confirms money-handling invariant held. |

## Checklist results (changed files)

- **Injection / code execution:** previously CRITICAL (`eval`), **now clean** —
  no `eval`, `exec`, `os.system`, `subprocess`, `pickle`, or string-built SQL in
  the changed files.
- **Hardcoded secrets:** none.
- **Insecure comparisons:** none (no secret/token comparison in scope).
- **Input validation:** strengthened — `parse_amount` now strictly validates;
  `split_evenly` guards `n > 0` and integer cents.
- **Unsafe dependencies:** none added; standard library only.
- **XSS / CSRF:** N/A — no web surface in this app.

## Overall posture

**PASS.** The one critical issue (SEC-1 `eval` injection) is fully remediated
and proven closed by an abuse test. Remaining items are INFO-level hardening
suggestions, not vulnerabilities. No code was modified by this agent.

## References
- `context/bugs/001/fix-summary.md`
- `src/ledger/parser.py`, `src/ledger/calculator.py`
- Abuse test: `tests/test_parser.py`
