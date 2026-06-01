# Copilot / AI Editor Instructions — Virtual Card Lifecycle (FinTech)

These rules steer AI code completion and chat in this repository. The domain is
**regulated payments**; defaults that are fine elsewhere are unsafe here.
The authoritative, longer guide is [`agents.md`](../agents.md); this file is the
short, always-on version.

## Always

- Represent money as **integer minor units or `Decimal` + ISO 4217 currency**.
  Never `float`. Never a bare number without its currency.
- Make every state-changing operation **idempotent** (accept an
  `Idempotency-Key`); replays return the original result.
- Route every state change through the **audit writer**; an action isn't done
  until its audit record is written.
- Validate card state transitions against the allow-list in
  `specification.md` §6. Illegal transition → typed `InvalidTransition` (409).
- Use the uniform error envelope `{error, code, details[]}` with one documented
  `code` per error.
- Keep `domain/` pure (no I/O): state machine, money, limit evaluation are
  pure functions.
- UTC, tz-aware, ISO 8601 timestamps everywhere.

## Never

- **Never** log, print, return-after-issuance, or persist a full **PAN** or
  **CVV**. Logs carry card *reference* + last-4 only.
- Never approve spend when a dependency needed to approve is unavailable —
  **fail safe to decline**.
- Never expose internal sequence IDs; surface opaque UUIDs.
- Never let a cardholder learn another user's card exists — respond `404`, not
  `403`, on cross-tenant access.
- Never do mixed-currency arithmetic without an explicit conversion step.
- Never mutate or delete an audit record.

## Naming & patterns

- Verbs for actions (`freeze_card`, `set_limits`, `authorize`), nouns for
  models (`Card`, `Money`, `LimitSet`).
- Spell out domain terms in public names (`authorization`, not `authz`).
- Money always travels as a `Money` value type in signatures.
- Prefer optimistic concurrency (version/ETag) over locks for card state.

## When unsure

Stop and ask. In payments a confident wrong guess (approve instead of decline,
PAN in a log) is a compliance incident, not a bug. Cite the `MO-n` / `EC-n`
you're working from in questions and PRs.
