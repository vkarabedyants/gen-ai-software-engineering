# Verified Research — Bug 001

> Produced by the **Bug Research Verifier** using the
> `skills/research-quality-measurement.md` skill. Read-only verification of
> `research/codebase-research.md` against the before-state of record in
> `bug-context.md`.

## 1. Verification Summary

- **Result:** `pass`
- **Research Quality:** **Q4 — VERIFIED**
- **Claim accuracy ratio:** 3 / 3 = **1.00** (all claims resolved + exact)

## 2. Verified Claims

| Claim | Reference | Match | Evidence |
|-------|-----------|-------|----------|
| BUG-1 split drops remainder | `calculator.py` `split_evenly` | exact | Snippet `share = total_cents // n; return [share] * n` matches before-state; `sum([33,33,33]) = 99 ≠ 100` reproduced |
| BUG-2 empty crash | `calculator.py` `largest_debtor` | exact | `min(net_balances, …)` over `{}` raises `ValueError` — confirmed by language semantics |
| SEC-1 eval injection | `parser.py` `parse_amount` | exact | Snippet `return int(eval(text) * 100)` matches; `eval` on untrusted input is code execution |

## 3. Discrepancies Found

None. Every file:line reference resolved and every quoted snippet matched the
before-state byte-for-byte. No fabricated snippets, no broken references, no
unsupported root-cause claims.

## 4. Research Quality Assessment

**Q4 — VERIFIED.** Per the skill rubric: zero fabricated snippets, zero broken
references, all three root causes are supported by the cited code and by a
concrete reproduction (the `100/3` reconciliation example; the empty-dict
`min()` semantics; the `eval` sink). Claim-accuracy ratio is 1.00, which clears
the Q4 bar ("all exact, root cause supported"). Safe for the Bug Planner to
plan fixes directly.

## 5. References (independently confirmed)

- `src/ledger/calculator.py` → `split_evenly`, `largest_debtor`
- `src/ledger/parser.py` → `parse_amount`
- `context/bugs/001/bug-context.md` (before-state of record)
