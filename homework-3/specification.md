# Virtual Card Lifecycle — Feature Specification

> Ingest the information in this file, implement the Low-Level Tasks, and
> generate the code that satisfies the High- and Mid-Level Objectives.
> This is a **specification-only** deliverable (Homework 3). No code is
> shipped in this repository; the tasks below are written so an engineering
> team — or an AI coding agent — could execute them without guessing.

**Document status:** v1.0 · Owner: Cards Platform team · Last reviewed: 2026-05-25
**Traceability convention:** every Mid-Level Objective has an ID (`MO-n`).
Every Low-Level Task names the `MO-n` it serves and ends with explicit
**Acceptance Criteria (AC)**. Non-functional targets carry IDs (`NFR-n`).
Edge cases carry IDs (`EC-n`). This lets a reviewer trace **goal → objective
→ task → acceptance check** in both directions.

---

## 1. High-Level Objective

**Give cardholders self-service control over virtual payment cards — issue,
freeze/unfreeze, set spending limits, replace, and view transactions — while
giving internal ops/compliance a fully auditable, least-privilege view of
every state change.**

**Scope boundary (one sentence):** this feature governs the *lifecycle and
controls* of already-provisioned virtual cards within one issuer program; it
does **not** cover card-network authorization, settlement, KYC onboarding, or
physical card fulfilment (those are upstream/downstream systems consumed via
documented interfaces).

---

## 2. Stakeholders & Views

| Stakeholder | Primary needs | View boundary |
|-------------|---------------|---------------|
| **End-user (cardholder)** | Issue/freeze/unfreeze own cards, set own limits, replace a compromised card, see own transactions | Only their own cards; **never** sees full PAN after issuance, only last 4 |
| **Internal Ops** | Investigate a card, freeze on suspicion, see masked card + full state history | All cards in program; **masked** PAN; actions require reason code |
| **Compliance / Audit** | Reconstruct who-did-what-when, export immutable audit trail, prove control enforcement | Read-only audit store; no mutation; no PAN at all |
| **Fraud (secondary)** | Auto-freeze via signal, raise review | System actor; acts through the same state machine as humans |

---

## 3. Mid-Level Objectives (the testable "what")

Each is **observable** — it states what changes in the world when it succeeds.

- **MO-1 — Card issuance.** A cardholder can issue a virtual card; the system
  returns a card reference and last-4, persists the card in `active` state,
  and emits an `card.issued` audit event. The full PAN is never returned by
  the lifecycle API after the single issuance response.
- **MO-2 — Freeze / unfreeze.** A cardholder or ops actor can move a card
  between `active` and `frozen`; a frozen card declines new authorizations;
  the transition is idempotent and audited with an actor + reason.
- **MO-3 — Spending limits.** A cardholder can set per-transaction and
  rolling-window (daily/monthly) limits; limits are enforced at authorization
  time; limit changes are versioned and audited; a limit can never be set
  above the program ceiling.
- **MO-4 — Card replacement.** A cardholder can replace a compromised card;
  the old card is permanently `closed` (terminal), a new card is issued,
  pending authorizations on the old card are handled per a defined rule, and
  the linkage old→new is recorded.
- **MO-5 — Transaction visibility.** A cardholder sees a paginated,
  chronologically stable list of their card's transactions with masked data;
  ops sees the same with additional state-history context.
- **MO-6 — Auditability.** Every state-changing action produces an immutable,
  append-only audit record sufficient for compliance to reconstruct the
  sequence of events for any card without access to sensitive data.
- **MO-7 — Authorization decision hook.** Given an incoming authorization, the
  system returns approve/decline based on card state + limits, deterministically
  and within a strict latency budget (see NFR-1).

---

## 4. Non-Functional & Policy Requirements

Stated as **targets/ranges**, not "should be fast". Hypothetical numbers are
labelled **(assumed target)** with a rationale.

### Performance / SLO

- **NFR-1 — Authorization decision latency.** The `authorize` decision
  (state + limit check) must complete in **p99 ≤ 50 ms, p50 ≤ 10 ms**
  server-side, excluding network. *(assumed target — card networks typically
  allow ~2 s round-trip end-to-end including the issuer; budgeting ≤50 ms for
  our internal decision leaves headroom for network, fraud scoring, and
  settlement hops.)*
- **NFR-2 — Lifecycle action latency.** Issue/freeze/unfreeze/limit/replace
  user-facing actions: **p99 ≤ 400 ms, p50 ≤ 120 ms** server-side.
- **NFR-3 — Read-after-write consistency.** After a successful freeze, any
  subsequent `authorize` for that card must observe `frozen` with
  **time-to-consistency = 0 (strongly consistent)** — a freeze that an attacker
  could outrun is a control failure. Transaction *list* reads may be eventually
  consistent within **≤ 2 s**.
- **NFR-4 — Throughput.** Sustain **≥ 2,000 authorize decisions/sec** per
  region at the stated latency. *(assumed target for a mid-size program;
  scale horizontally.)*
- **NFR-5 — Pagination.** Transaction listing returns **≤ 100 items/page**,
  default 25, cursor-based (not offset) so concurrent inserts don't shift pages.

### Security / Privacy

- **NFR-6 — PAN handling.** The full PAN (Primary Account Number) is **never
  logged, never returned after issuance, never stored in plaintext**. Only a
  network token reference + last-4 + BIN are persistable. CVV is never
  persisted at all. (PCI DSS posture; see EC table for leak paths.)
- **NFR-7 — Least privilege.** Each view (§2) maps to a role; an actor can only
  read/act within its boundary. Ops actions require a **reason code**;
  compliance is read-only.
- **NFR-8 — Encryption.** Sensitive references encrypted at rest (envelope
  encryption, KMS-managed keys) and TLS 1.2+ in transit.

### Reliability / Audit

- **NFR-9 — Audit immutability.** Audit records are **append-only**; no API
  path updates or deletes them; tampering is detectable (hash-chained or
  WORM store).
- **NFR-10 — Idempotency.** Every state-changing endpoint accepts an
  `Idempotency-Key`; a retried key returns the original result without
  re-applying the effect. Retention of keys **≥ 24 h**.
- **NFR-11 — Availability.** Authorize path target **99.95%** monthly;
  lifecycle actions **99.9%**. Authorize must **fail-safe**: if the limit
  store is unreachable, the decision is **decline** (never approve on
  uncertainty for spend).

### Money & Identifier formatting

- **NFR-12 — Money.** All monetary values use a **minor-unit integer**
  (e.g. cents) or `Decimal` — **never floats**. Every amount carries an ISO
  4217 currency. Mixed-currency math is forbidden without explicit conversion.
- **NFR-13 — Identifiers.** Card IDs are opaque UUIDv4 surfaced to clients;
  internal sequence numbers are never exposed. Audit event IDs are
  monotonic + timestamped.

---

## 5. Implementation Notes (guardrails an agent must not violate)

- **Money:** integer minor units or `Decimal`; never `float`. Currency always
  travels with the amount. Round half-even only at presentation, never in
  storage.
- **Idempotency:** writes are idempotent by `Idempotency-Key`; replays are
  safe. Freeze/unfreeze are idempotent by *target state* too (freezing a frozen
  card is a no-op success, not an error).
- **State machine:** card state transitions are explicit and validated against
  an allow-list (see §6). Illegal transitions return a typed error, never a
  silent pass. `closed` is terminal.
- **Error semantics:** uniform error envelope `{error, code, details[]}`;
  4xx for client/validation, 409 for state conflicts and idempotency replays
  with differing bodies, 422 for limit-ceiling violations, 5xx only for genuine
  server faults. Authorize uses approve/decline payloads, not HTTP errors, for
  business declines.
- **PAN/PII:** never log PAN, CVV, or full track data; structured logs carry
  only card *reference* IDs + last-4. Redaction is enforced at the logging
  boundary, not left to callers.
- **Audit-first:** a state change is not "done" until its audit record is
  durably written. If audit write fails, the action fails (audit and effect
  are committed atomically or compensated).
- **Time:** all timestamps UTC, ISO 8601, tz-aware; rolling-window limits
  computed in a defined timezone (program-level config) to avoid
  midnight-boundary disputes.
- **Concurrency:** card state and limit version use optimistic concurrency
  (version/ETag); concurrent conflicting writes resolve to one winner, the
  loser gets 409 and must re-read.

---

## 6. Card State Machine (normative)

```
            issue
   (none) ──────────▶ active ◀───────┐
                       │  ▲           │ unfreeze
                 freeze│  │unfreeze   │
                       ▼  │           │
                     frozen ──────────┘
                       │
              replace/ │  (old card)
              close    ▼
                     closed   (TERMINAL — no outgoing transitions)
```

Allowed transitions (everything else is illegal → typed `409 invalid_transition`):

| From | Event | To | Notes |
|------|-------|----|-------|
| (none) | issue | active | MO-1 |
| active | freeze | frozen | idempotent; MO-2 |
| frozen | unfreeze | active | idempotent; MO-2 |
| active | freeze | frozen | — |
| active/frozen | replace | closed (+ new active card) | MO-4 |
| active/frozen | close | closed | terminal |
| closed | * | — | rejected, terminal |

---

## 7. Context

### Beginning context (what exists before work starts — hypothetical but specific)

- An **issuer-processor interface** (external) that can mint a network token +
  PAN for a new card and route authorization callbacks to us. Consumed via a
  documented client; we own no PAN storage.
- A **card-state datastore** (strongly consistent, e.g. a relational DB or a
  consistent KV) — empty of cards.
- An **append-only audit store** (WORM/hash-chained) — empty.
- An **identity/authorization service** that authenticates actors and provides
  role claims (cardholder / ops / compliance / fraud-system).
- A **transactions feed** (read model) populated by the processor's cleared +
  pending transactions, keyed by card reference.
- No lifecycle service code yet. Files that exist: this `specification.md`,
  `agents.md`, the AI rules, `README.md`.

### Ending context (what exists after the tasks are done)

- A **card lifecycle service** exposing the operations in §3 behind the state
  machine in §6, enforcing all NFRs.
- A **limit engine** consulted by the authorize hook.
- An **audit writer** that every mutation funnels through.
- A **transaction read API** with cursor pagination.
- A documented **error catalogue** and **event catalogue**.
- A **test corpus** (as documentation here): unit/integration/e2e categories,
  fixtures, and reconciliation checks described per task.
- **Compliance documentation**: which control each objective enforces.

---

## 8. Low-Level Tasks

Tasks are sized as **executable slices**. Each names the objective it serves
and ends with **Acceptance Criteria**. Ordering reflects dependencies.

### T1 — Card domain model & state machine
**Serves:** MO-1, MO-2, MO-4 · **Prompt:** "Create the `Card` domain model and
a pure state-machine module enforcing the transition table in §6. Reject
illegal transitions with a typed `InvalidTransition` error. `closed` is
terminal."
**Create/Update:** `domain/card.py`, `domain/state_machine.py`
**Functions:** `Card`, `transition(card, event) -> Card`, `can_transition(...)`
**Details:** state enum {active, frozen, closed}; transition is pure (no I/O);
each transition stamps `version += 1` for optimistic concurrency.
**AC:**
- (a) Every transition in §6 table succeeds; every transition **not** in the
  table raises `InvalidTransition`.
- (b) `freeze` on a `frozen` card returns success and does **not** increment
  version (true idempotency).
- (c) Any event applied to `closed` raises `InvalidTransition`.

### T2 — Money & identifier value types
**Serves:** NFR-12, NFR-13 · **Prompt:** "Create a `Money` value type backed by
integer minor units + ISO 4217 currency, and an opaque `CardId` (UUIDv4).
Forbid float construction and mixed-currency arithmetic."
**Create/Update:** `domain/money.py`, `domain/ids.py`
**Functions:** `Money`, `Money.add`, `Money.__lt__`, `CardId.new()`
**Details:** constructing `Money` from a float raises; `add`/compare across
currencies raises `CurrencyMismatch`.
**AC:**
- (a) `Money(1050, "USD")` renders as `$10.50`; round-trips without float drift.
- (b) `Money.from_float(...)` does not exist or raises by design.
- (c) Adding `USD + EUR` raises `CurrencyMismatch`.

### T3 — Issuance
**Serves:** MO-1, NFR-6 · **Prompt:** "Implement card issuance: call the
issuer-processor to mint a token, persist a card in `active`, return reference
+ last-4 + BIN. Never persist or return full PAN after this response; never
log it."
**Create/Update:** `service/issuance.py`
**Functions:** `issue_card(holder_id, currency, idempotency_key) -> IssueResult`
**Details:** PAN exists only transiently in memory; only token ref + last-4 +
BIN are stored; emits `card.issued` audit event before returning.
**AC:**
- (a) Response contains last-4 and a card reference, **no full PAN**.
- (b) Datastore row contains **no** plaintext PAN/CVV (assert by schema +
  inspection fixture).
- (c) Re-sending the same `idempotency_key` returns the **same** card, mints
  nothing new (NFR-10).
- (d) A log-capture test asserts no 16-digit PAN pattern appears in any log line.

### T4 — Freeze / Unfreeze
**Serves:** MO-2, NFR-3, NFR-10 · **Prompt:** "Implement freeze/unfreeze going
through the state machine, idempotent by target state, audited with actor +
reason, strongly consistent before returning."
**Create/Update:** `service/lifecycle.py`
**Functions:** `freeze(card_id, actor, reason, key)`, `unfreeze(...)`
**Details:** ops actor must supply a reason code; cardholder reason optional;
write is committed with audit atomically; returns new version/ETag.
**AC:**
- (a) After a 2xx freeze, an immediate `authorize` on the same card observes
  `frozen` (NFR-3, no race window).
- (b) Freezing an already-frozen card returns 2xx, no duplicate audit event,
  no version bump.
- (c) Ops freeze without a reason code is rejected `422`.

### T5 — Limit engine
**Serves:** MO-3, NFR-12 · **Prompt:** "Implement per-transaction and rolling
daily/monthly limits in `Money`. Versioned, audited, never above program
ceiling. Pure evaluation function for the authorize hook."
**Create/Update:** `service/limits.py`
**Functions:** `set_limits(card_id, limits, actor, key)`,
`evaluate(card, amount, window_spend) -> LimitDecision`
**Details:** windows computed in program timezone; ceiling check on write;
evaluation is pure & side-effect-free for testability.
**AC:**
- (a) Setting a per-tx limit above the program ceiling → `422 limit_exceeds_ceiling`.
- (b) An amount equal to the limit is **approved**; limit + 1 minor unit is
  **declined** (boundary).
- (c) Rolling window resets at the configured tz midnight, verified by a
  fixture spanning the boundary.

### T6 — Authorize decision hook
**Serves:** MO-7, NFR-1, NFR-11 · **Prompt:** "Implement the authorize hook:
given an incoming auth, return approve/decline from state + limits,
deterministically, fail-safe to decline if the limit store is unreachable."
**Create/Update:** `service/authorize.py`
**Functions:** `authorize(card_id, amount, window_spend) -> AuthDecision`
**Details:** declines are **business payloads** (approve/decline + reason), not
HTTP 5xx; frozen/closed → decline; limit store error → decline + alert.
**AC:**
- (a) Frozen card → decline `card_frozen`; closed → decline `card_closed`.
- (b) Limit store timeout → decline `limit_unavailable`, and an alert metric
  increments (NFR-11 fail-safe).
- (c) p99 decision latency ≤ 50 ms under NFR-4 load (perf test, see T11).

### T7 — Card replacement
**Serves:** MO-4 · **Prompt:** "Implement replacement: close the old card
(terminal), issue a new one, record old→new linkage, define handling of
pending authorizations on the old card."
**Create/Update:** `service/replacement.py`
**Functions:** `replace_card(old_id, actor, key) -> ReplaceResult`
**Details:** old card → `closed`; pending auths on the old card are allowed to
**settle** (documented rule) while no *new* auths are accepted; linkage stored
+ audited.
**AC:**
- (a) After replace, old card is `closed` and rejects new authorize; new card
  is `active`.
- (b) `old→new` linkage is queryable and present in the audit trail.
- (c) A new authorize on the old card declines `card_closed`; a pending auth
  that arrived before close still settles per rule (fixture).

### T8 — Transaction listing (cursor pagination)
**Serves:** MO-5, NFR-5 · **Prompt:** "Implement cursor-paginated, masked
transaction listing, chronologically stable under concurrent inserts."
**Create/Update:** `api/transactions.py`
**Functions:** `list_transactions(card_id, cursor, limit) -> Page`
**Details:** cursor encodes (timestamp, tie-break id); masked amounts/refs;
ops view adds state-history join.
**AC:**
- (a) Page size capped at 100, default 25; `limit=500` is clamped or `422`.
- (b) Inserting a new transaction mid-pagination does **not** duplicate or skip
  rows already returned (stability fixture).
- (c) Response contains last-4 only, never full PAN.

### T9 — Audit writer & event catalogue
**Serves:** MO-6, NFR-9 · **Prompt:** "Implement an append-only audit writer
every mutation funnels through; define the event catalogue; make tampering
detectable."
**Create/Update:** `audit/writer.py`, `docs/event-catalogue.md`
**Functions:** `record(event) -> AuditId`
**Details:** events: `card.issued`, `card.frozen`, `card.unfrozen`,
`card.limits_changed`, `card.replaced`, `card.closed`; each carries actor,
reason?, before/after state, UTC time, correlation id; hash-chained.
**AC:**
- (a) No API path can update/delete an audit record (attempt → method not
  allowed / not implemented).
- (b) For a scripted lifecycle (issue→freeze→limit→replace), the audit trail
  alone reconstructs the exact ordered sequence.
- (c) Mutating a stored audit record breaks the hash chain and is detected by a
  verifier job.

### T10 — Error & uniform envelope
**Serves:** §5 error semantics · **Prompt:** "Implement the uniform error
envelope and map domain errors to HTTP codes per §5."
**Create/Update:** `api/errors.py`, `docs/error-catalogue.md`
**Functions:** `to_response(exc) -> (status, body)`
**Details:** `{error, code, details[]}`; 409 invalid_transition &
idempotency-conflict; 422 limit/validation; 5xx only genuine faults.
**AC:**
- (a) Every typed domain error maps to exactly one documented `code`.
- (b) Idempotency replay with an identical body returns the original 2xx;
  replay with a **different** body for the same key returns `409`.

### T11 — Verification corpus (documented test plan)
**Serves:** all MO + NFR · **Prompt:** "Document the test categories, fixtures,
and reconciliation checks proving each objective."
**Create/Update:** `docs/verification.md`
**Details:** see §9 — this task formalises the mapping objective → test.
**AC:**
- (a) Every `MO-n` lists at least one unit + one integration check.
- (b) Performance tests assert NFR-1/NFR-4 with explicit percentiles.
- (c) A reconciliation check compares issued-card count vs. audit
  `card.issued` count and fails on drift.

### T12 — Compliance control mapping
**Serves:** MO-6, NFR-6/7/9 · **Prompt:** "Document which control each objective
enforces (PCI scope, least-privilege, audit immutability) for compliance
review."
**Create/Update:** `docs/compliance-map.md`
**Details:** map PAN handling → PCI; reason codes + roles → access control;
hash-chained audit → tamper-evidence.
**AC:**
- (a) Each NFR in the security/audit group references the control it satisfies
  and the task(s) that implement it.
- (b) A compliance reviewer can, for any control, follow the map to the exact
  spec section and task ID without reading code — verified by a checklist that
  resolves every entry to a `(NFR-n, T-n)` pair.

---

## 9. Verification (how we know each objective is met)

| Objective | Unit check | Integration / e2e check | Data fixture / reconciliation |
|-----------|-----------|--------------------------|-------------------------------|
| MO-1 issue | state=active, last-4 only | issue→read returns card; no PAN in logs | issued count == `card.issued` audit count |
| MO-2 freeze | transition table, idempotency | freeze then authorize → declined (NFR-3) | freeze events have actor+reason |
| MO-3 limits | boundary at exactly limit | set→authorize at/over limit | window-boundary fixture (tz midnight) |
| MO-4 replace | old→closed, new→active | new auth on old → declined; linkage present | pending-auth-settles fixture |
| MO-5 list | cursor encode/decode | stable pagination under concurrent insert | page never dup/skip |
| MO-6 audit | append-only enforced | scripted lifecycle reconstructed from audit | hash-chain verifier passes; drift check |
| MO-7 authorize | state+limit matrix | fail-safe decline on store outage | p99 ≤ 50 ms under load (T11) |

**Review checkpoints (manual / compliance):**
1. PAN-leak review: grep fixtures + logs for 13–19 digit sequences → must be 0.
2. Least-privilege review: each role can only reach its §2 boundary.
3. Audit-immutability review: attempt update/delete → blocked + chain intact.

---

## 10. Edge Cases & Failure Modes

Scoped to virtual-card lifecycle. **EC-id → trigger → expected behavior
(user-visible + audit/compliance implication).**

| ID | Trigger | Expected behavior | Compliance / audit implication |
|----|---------|-------------------|--------------------------------|
| EC-1 | Freeze a card that's already frozen | 2xx no-op success; no new audit event; no version bump | Idempotency; avoids audit noise |
| EC-2 | Unfreeze a `closed` card | `409 invalid_transition` | Terminal state honored; attempt is itself audited as a denied action |
| EC-3 | Two concurrent freezes (or freeze+limit) on same card | One wins; loser gets `409 version_conflict`, must re-read | Optimistic concurrency; no lost update |
| EC-4 | Authorize arrives in the gap "user pressed freeze" | Strong consistency (NFR-3) → authorize sees `frozen` → decline | A freeze that can be outrun is a control failure |
| EC-5 | Set limit above program ceiling | `422 limit_exceeds_ceiling`; no change persisted | Prevents control bypass |
| EC-6 | Set negative or non-2-decimal limit | `422 invalid_amount` | Money invariants (NFR-12) |
| EC-7 | Limit store unreachable during authorize | **Decline** `limit_unavailable` + alert | Fail-safe: never approve on uncertainty (NFR-11) |
| EC-8 | Replace a card with pending authorizations | Old → closed for *new* auths; pending settle per rule; linkage recorded | Funds integrity; documented settlement rule |
| EC-9 | Duplicate issuance retry (same idempotency key) | Return original card; mint nothing | NFR-10; no duplicate cards/charges |
| EC-10 | Pagination while new transactions arrive | Cursor stability — no dup/skip of already-returned rows | Accurate statements; dispute-defensible |
| EC-11 | Cardholder requests another user's card | `404` (not `403`) to avoid existence disclosure | Least privilege + enumeration resistance |
| EC-12 | Audit write fails mid-action | Whole action fails/compensates; no "silent" state change | Audit-first invariant (§5) |
| EC-13 | Empty states (no cards / no transactions) | Well-formed empty list + empty page cursor, never error | Predictable UX |
| EC-14 | Stale read after write on transaction list | Allowed ≤ 2 s eventual (NFR-3); list labels freshness if relevant | Bounded staleness documented |
| EC-15 | Fraud-system auto-freeze | Goes through the **same** state machine + audit as a human freeze | Uniform control surface; no privileged backdoor |
| EC-16 | Mixed-currency limit vs. transaction | `CurrencyMismatch` rejected at set time, not authorize time | Fail early; no ambiguous math |
| EC-17 | Clock skew / DST at rolling-window boundary | Windows computed in program tz; boundary fixture proves correctness | Avoids disputed daily-limit resets |

---

## 11. Open Questions / Assumptions

- **Pending-auth settlement on replace (EC-8):** assumed "let pending settle,
  block new". An alternative (reverse pending) would need product sign-off.
- **Rolling window timezone:** assumed a single program-level tz; multi-region
  programs may need per-holder tz — out of scope for v1, flagged.
- **Numbers labelled (assumed target)** in §4 are placeholders pending real
  traffic data; the rationale explains why they're reasonable for FinTech UX.
