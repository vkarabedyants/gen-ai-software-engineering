---
name: unit-tests-FIRST
description: The FIRST principles every generated unit test must satisfy. Used
  by the Unit Test Generator when producing tests and writing test-report.md.
---

# Skill: FIRST Unit-Testing Principles

The **Unit Test Generator** must make every generated test satisfy **FIRST**.
The agent must include a short FIRST self-check in `test-report.md`.

## The five principles

### F — Fast
Tests run in milliseconds. No network, no real DB, no `sleep`, no large file
I/O. A whole module's unit tests should finish in well under a second so the
suite is run constantly.
> Check: no socket/HTTP calls; no unbounded loops; tmp files only via
> `tmp_path`.

### I — Independent
No test depends on another's side effects or on execution order. Shared state
is reset by fixtures. Tests can run in any order or in parallel.
> Check: no module-level mutable state leaking between tests; each test builds
> its own inputs.

### R — Repeatable
Deterministic in any environment. No reliance on wall-clock time, locale,
timezone, randomness, or machine specifics. If randomness or time is needed,
it is injected or seeded.
> Check: no bare `datetime.now()`/`random` in assertions; no environment
> coupling.

### S — Self-validating
Each test asserts a concrete expected outcome and passes or fails on its own —
no manual inspection of output, no "eyeball the log". One clear reason to fail.
> Check: every test has at least one `assert`; failures name the expectation.

### T — Timely
Tests target the **changed/new code** and are written alongside the fix, not
months later. For this pipeline, the generator writes tests **only** for the
files listed in `fix-summary.md`.
> Check: every generated test file maps to a changed source file.

## Required output sections in `test-report.md`

1. **Scope** — which changed files were targeted (from `fix-summary.md`).
2. **Generated Tests** — table: test file → source under test → # tests → what
   it covers (happy path, boundary, failure/abuse).
3. **FIRST Self-Check** — one line per principle (F/I/R/S/T) stating how the
   suite satisfies it.
4. **Run Result** — command, pass/fail counts, duration, coverage if available.
5. **References** — changed files and the tests that now guard them.

## Hard rules

- Cover at minimum: one happy path, one boundary, and one failure/abuse case
  per changed unit.
- For a security fix, include an **abuse test** that proves the exploit no
  longer works (e.g. an injection payload now raises instead of executing).
- Never weaken an assertion to make a flaky test pass — fix the test or the
  code.
