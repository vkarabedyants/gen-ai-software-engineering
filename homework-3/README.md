# 📐 Homework 3 — Specification-Driven Design: Virtual Card Lifecycle

> **Student:** Victor
> **Date:** 2026-05-25
> **AI tools used:** Claude Code (Anthropic, Opus 4.7, 1M context)
> **Deliverable type:** specification package — **no code** (per assignment)

## Task summary

Design a **layered specification package** for a regulated-FinTech feature. The
graded artifact is the *specification itself*: how clearly the problem is
decomposed, how traceable requirements are from goals down to tasks, and how
well it anticipates edge cases, verification, and non-functional targets.

I chose the **virtual card lifecycle** domain (issue, freeze/unfreeze, set
limits, replace, view transactions) with end-user, ops, and compliance views.

## Deliverables in this folder

| File | Audience | Purpose |
|------|----------|---------|
| [`specification.md`](specification.md) | Engineers + AI agent | The layered spec: objectives → NFRs → impl notes → context → 12 low-level tasks with acceptance criteria; integrated edge-cases, verification, performance |
| [`agents.md`](agents.md) | AI coding partner | How an agent must behave: stack, banking rules, testing/verification, security, edge-case handling, Definition of Done |
| [`.github/copilot-instructions.md`](.github/copilot-instructions.md) | Copilot/AI editor | Always-on short rules (Always / Never / Naming) |
| [`.claude/rules.md`](.claude/rules.md) | Claude Code | Project rules mirror with FinTech defaults |
| [`tests/`](tests/) | Reviewer / CI | Executable spec-validation suite (38 tests) — proves structural completeness, traceability, and rubric coverage |
| `README.md` | Reviewer | This file: rationale + best-practice map |

## Rationale — why the spec is written this way

**Traceability over prose.** Every Mid-Level Objective has an ID (`MO-n`),
every Low-Level Task names the objective it serves and ends with explicit
**Acceptance Criteria**, and NFRs/edge-cases carry IDs (`NFR-n`, `EC-n`). A
reviewer can walk **goal → objective → task → acceptance check** in either
direction. This is the property the rubric rewards ("traceability from goals to
tasks"), so I made IDs first-class instead of relying on section proximity.

**Edge cases, verification, and performance are integrated, not appended.** The
assignment explicitly warns against relegating these to "a single vague bullet":
- **Edge cases** live in spec §10 as a 17-row table (`EC-1..EC-17`), each with
  a trigger, expected user-visible behavior, **and** its audit/compliance
  implication — scoped to card lifecycle, not a generic security essay.
- **Verification** is spec §9 (objective → unit/integration/fixture matrix) plus
  per-task Acceptance Criteria and a dedicated task T11 that formalizes the test
  corpus, including a reconciliation check (issued count vs. `card.issued`
  audit count).
- **Performance** is spec §4 with measurable percentile budgets (NFR-1 authorize
  p99 ≤ 50 ms, NFR-4 ≥ 2,000 decisions/sec, NFR-5 pagination caps). Numbers are
  labelled **(assumed target)** with rationale.

**Why these performance targets.** Card networks generally allow ~2 s for the
full authorization round-trip including the issuer. Budgeting **≤ 50 ms p99**
for *our internal* state+limit decision (NFR-1) leaves generous headroom for
network hops, fraud scoring, and settlement, while staying invisible in
end-user UX. Lifecycle actions (NFR-2, p99 ≤ 400 ms) match a "tap and it's
done" mobile expectation. Throughput (NFR-4, 2k/sec/region) is a mid-size
program assumption that scales horizontally; it's labelled assumed because real
sizing needs production traffic.

**Why this verification depth.** In payments the expensive failures are silent
ones — a freeze that can be outrun (EC-4), a PAN that leaks into a log (T3 AC-d),
an audit gap that breaks a compliance reconstruction (T9 AC-b). So verification
emphasizes *fail-safe* and *reconstruct-from-audit* tests, boundary tests on
limits, and a PAN-leak scan — not just happy-path coverage numbers.

**Strong vs. eventual consistency, on purpose.** NFR-3 makes freeze→authorize
**strongly consistent** (a control), while transaction *list* reads may lag ≤ 2 s
(a convenience). Stating *where* each applies prevents an implementer from
"optimizing" the control path into a race.

## Industry best practices and where they appear

| Best practice | Where in the spec package |
|---------------|---------------------------|
| **PCI-DSS scope minimization** (tokenize; never store PAN/CVV) | `specification.md` NFR-6, tasks T3 (AC-b/d), `agents.md` §3.1, both AI-rule files ("Never") |
| **Audit-first / immutable audit trail** (WORM, hash-chained, tamper-evident) | `specification.md` NFR-9, MO-6, task T9, `agents.md` §3.2, §5 |
| **Idempotent financial writes** (Idempotency-Key, replay-safe) | `specification.md` NFR-10, impl notes §5, tasks T3/T4/T10, `agents.md` §3.3 |
| **Fail-safe / fail-closed on spend** (decline under uncertainty) | `specification.md` NFR-11, task T6 (AC-b), EC-7, `agents.md` §3.4 |
| **Explicit state machine with terminal states** | `specification.md` §6, task T1, EC-2 |
| **Optimistic concurrency** (no lost updates) | `specification.md` §5, EC-3, task T1 (version bump) |
| **Least privilege + enumeration resistance** (`404` not `403`) | `specification.md` §2, NFR-7, EC-11, AI-rule files |
| **Decimal/minor-unit money, currency-bound** | `specification.md` NFR-12, task T2, `agents.md` §2, §4 |
| **Cursor pagination for statement stability** | `specification.md` NFR-5, task T8 (AC-b), EC-10 |
| **Separation of pure domain vs. side effects** (testability) | `specification.md` tasks T1/T5/T6, `agents.md` §4 |
| **Reconciliation controls** (count drift detection) | `specification.md` §9, task T11 (AC-c) |
| **Property-based testing of invariants** | `agents.md` §5, applied to state machine + money |
| **Uniform error contract** | `specification.md` §5, task T10, error catalogue |
| **Timezone-correct rolling windows** (DST/midnight disputes) | `specification.md` §5, EC-17, task T5 (AC-c) |

## How AI was used

Claude Code drafted the layered specification, the agent guide, and the two
AI-rule files from the seed requirements in `TASKS.md`, then self-reviewed the
package against the assignment rubric (every cross-cutting requirement must
appear in the spec, not only here in the README) before finalizing. The
reasoning behind each non-functional target and the best-practice placements
above were chosen and justified rather than copied from the template.

---

<div align="center">

*Homework 3 of the AI-Assisted Development course — specification only, no code.*

</div>
