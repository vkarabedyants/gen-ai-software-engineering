# agents.md — AI Agent Operating Guide (Virtual Card Lifecycle)

This file tells an AI coding partner how to behave when implementing the
[`specification.md`](specification.md) in this repository. It is **binding**:
where this file and a generic best practice disagree, this file wins, because
the domain is **regulated FinTech**.

---

## 1. Mission & boundaries

- You implement the **virtual card lifecycle** feature defined in
  `specification.md`. Trace every change back to a Mid-Level Objective
  (`MO-n`) and satisfy the named Acceptance Criteria.
- You **do not** invent scope: card-network authorization, KYC, settlement,
  and fulfilment are external systems consumed via documented interfaces.
- If a requirement is ambiguous, **stop and ask** rather than guessing. In a
  payments domain, a confident wrong guess is worse than a question.

---

## 2. Tech stack assumptions

- **Language:** Python 3.12+. **Web:** FastAPI. **Validation:** Pydantic v2.
- **Money:** integer minor units or `Decimal` — **never `float`**. Use the
  `Money` value type from task T2.
- **Persistence:** strongly consistent store for card state; append-only WORM /
  hash-chained store for audit. Don't introduce a datastore the spec didn't
  name without asking.
- **Testing:** `pytest` (+ `pytest-cov`), `hypothesis` for property-based
  invariants. Target ≥ 90% line coverage; **100% on the state machine and the
  limit/authorize evaluation functions** — these are the money paths.
- **Time:** UTC, tz-aware, ISO 8601 everywhere.

---

## 3. Domain rules (banking — non-negotiable)

1. **Never log, return, or persist a full PAN or CVV.** After issuance, only
   token reference + last-4 + BIN may persist. Redaction happens at the logging
   boundary, not by asking callers to be careful.
2. **Audit-first.** A state change isn't "done" until its audit record is
   durably written. If the audit write can't happen, the action fails.
3. **Idempotent writes.** Every mutation takes an `Idempotency-Key`; replays
   return the original result. Freeze/unfreeze are also idempotent by target
   state (freezing a frozen card is a no-op success).
4. **Fail-safe on spend.** If a dependency needed to *approve* spend is
   unavailable, **decline**. Never approve under uncertainty.
5. **Explicit state machine.** Only the transitions in spec §6 are legal;
   anything else is a typed `InvalidTransition` (HTTP 409). `closed` is
   terminal.
6. **Least privilege.** Enforce the §2 view boundaries. A cardholder asking for
   another user's card gets `404` (not `403`) to avoid existence disclosure.
7. **Optimistic concurrency.** Card state and limits carry a version/ETag;
   conflicting concurrent writes → one winner, loser gets `409` and re-reads.

---

## 4. Code style & conventions

- Pure domain logic (`domain/`) has **no I/O** — state machine, money, limit
  evaluation are pure functions, trivially testable.
- Side effects (DB, processor, audit) live in `service/` and `audit/`.
- Uniform error envelope `{error, code, details[]}`. One documented `code` per
  domain error (see `docs/error-catalogue.md`, task T10).
- Names: `freeze_card`, `set_limits`, `authorize` — verbs for actions, nouns
  for models. No abbreviations for domain terms (`authorization`, not `authz`,
  in public names).
- Every monetary value in a signature is a `Money`, never a bare int/float, so
  currency can't get lost.

---

## 5. Testing & verification expectations

- For each `MO-n`: at least one **unit** test (pure logic) and one
  **integration** test (through the service). See spec §9.
- **Boundary tests are mandatory** for limits: amount == limit approves,
  amount == limit + 1 minor unit declines.
- **Property-based** (Hypothesis): the state machine never reaches an illegal
  state from any sequence of events; `Money` arithmetic never drifts.
- **Fail-safe test:** simulate limit-store outage → authorize declines + alert.
- **PAN-leak test:** capture all logs in a scenario, assert no 13–19 digit
  sequence appears.
- **Audit reconstruction test:** a scripted lifecycle is fully reconstructable
  from the audit trail alone.
- A change that lowers coverage on a money path or removes an AC check is **not
  acceptable** — flag it instead of merging.

---

## 6. How to treat edge cases (spec §10)

- Implement each `EC-n` deliberately; don't let them fall out as accidental
  behavior. Where the spec states the expected outcome, match it exactly,
  including the **audit implication**.
- A denied action (e.g. unfreeze a closed card, EC-2) is itself an
  **auditable event** — record the attempt, then reject.
- Prefer **explicit empty states** (EC-13) over errors for "nothing here".

---

## 7. Security & compliance constraints

- PCI scope minimization: keep PAN out of our systems entirely (token model).
- Encryption at rest (KMS envelope) for any sensitive reference; TLS 1.2+ in
  transit.
- Ops actions require a **reason code**; compliance role is **read-only** and
  has **no** PAN access at all.
- Don't add telemetry/log fields without checking them against the PAN/PII
  redaction rule first.

---

## 8. Definition of Done for any task

A task is done only when **all** hold:

- [ ] Code satisfies every Acceptance Criterion listed under the task in
      `specification.md`.
- [ ] Traces to a `MO-n`; the link is stated in the PR description.
- [ ] Unit + integration tests added; money/state paths at 100%.
- [ ] No PAN/CVV in code, logs, fixtures, or tests.
- [ ] Mutations go through the audit writer; audit-first invariant holds.
- [ ] Errors use the uniform envelope with a documented `code`.
- [ ] Idempotency honored for writes.
- [ ] If anything was ambiguous, the question was raised, not guessed.
