# Claude Code Project Rules — Virtual Card Lifecycle

Project-specific rules for AI work in this repository. Mirrors
[`.github/copilot-instructions.md`](../.github/copilot-instructions.md) and
defers to [`agents.md`](../agents.md) for the full guide. Domain: **regulated
FinTech**.

## Non-negotiable FinTech defaults

1. **Money:** integer minor units or `Decimal`, always with ISO 4217 currency.
   **Never `float`** — float money is a bug. Use the `Money` value type
   (spec task T2).
2. **PAN/CVV:** never logged, never returned after issuance, never stored in
   plaintext. Redact at the logging boundary. A 13–19 digit sequence in a log
   is a failing test.
3. **Audit-first:** no state change is complete until its append-only audit
   record is durably written. Audit + effect commit atomically or compensate.
4. **Idempotency:** all writes accept `Idempotency-Key`; replays are no-ops
   returning the original result. Freeze/unfreeze idempotent by target state.
5. **Fail-safe:** if approving spend needs a dependency that's down, **decline**.
6. **State machine:** only spec §6 transitions are legal; `closed` is terminal;
   illegal → `409 invalid_transition`.
7. **Least privilege:** enforce §2 view boundaries; cross-tenant read → `404`.

## Working style

- Trace each change to a Mid-Level Objective (`MO-n`) and satisfy its
  Acceptance Criteria; name the link in the PR.
- Keep `domain/` pure and 100%-tested; push I/O to `service/` and `audit/`.
- Add unit **and** integration tests per objective (spec §9). Boundary tests on
  limits are mandatory.
- Use the uniform error envelope `{error, code, details[]}`.

## What to avoid

- Introducing datastores, queues, or external calls the spec didn't name —
  ask first.
- "Temporary" PAN logging for debugging — never, even locally.
- Silent handling of illegal transitions or limit-ceiling breaches — always
  typed errors.
- Offset pagination for transactions — use cursor pagination (NFR-5) for
  stability under concurrent inserts.

## When ambiguous

Ask. Reference the relevant `MO-n` / `EC-n` / `NFR-n`. A wrong default in
payments is a compliance incident, not a style nit.
