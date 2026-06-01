# AI Interactions — Homework 4

> **Tool:** Claude Code (Anthropic) — `claude-opus-4-7` (1M context), CLI on
> Windows 11 / PowerShell. Agents within the pipeline are configured for
> `opus` (verification/security) and `sonnet` (fix/test) per their frontmatter.
> **Date:** 2026-06-01 · **Author:** Victor

Textual stand-in for the "screenshot of AI tool interactions" deliverable.

## Prompt

> дальше - hw4

(Continuing the homework sequence; HW1–HW3 conventions carried over: verify
locally + in Docker, no commits without explicit ask, `docs/ai-interactions.md`
as the AI-screenshot stand-in.)

## What the assistant did

1. **Read** `homework-4/TASKS.md` — a 4-agent pipeline (Research Verifier, Bug
   Fixer, Security Verifier, Unit Test Generator), a sample app with seeded
   bugs + a security issue, two skills, and a single-command runner with
   explicit per-agent model selection.

2. **Built the sample app** `splitwise-lite` (`src/ledger/`, dependency-free)
   with three seeded defects: a money-reconciliation bug (`split_evenly` drops
   remainder cents), an empty-input crash (`largest_debtor({})`), and a
   CRITICAL code-injection vulnerability (`parse_amount` used `eval()`). The
   committed code is the fixed state; the buggy before-state is preserved in
   `context/bugs/001/bug-context.md`.

3. **Wrote two skills:** `research-quality-measurement.md` (quality levels
   Q1–Q4 + rubric, used by the Research Verifier) and `unit-tests-FIRST.md`
   (FIRST principles, used by the Unit Test Generator).

4. **Wrote the four required agent definitions** in `agents/`, each with an
   explicit `model:` in frontmatter and a "Why model = …" justification:
   - Research Verifier → `opus` (high-leverage verification)
   - Bug Fixer → `sonnet` (mechanical plan execution)
   - Security Verifier → `opus` (adversarial reasoning)
   - Unit Test Generator → `sonnet` (structured test scaffolding)

5. **Ran the pipeline** (acting as the agents) to produce the six artifacts in
   `context/bugs/001/`:
   - `research/codebase-research.md` — the three findings with file:line
   - `research/verified-research.md` — **Q4 VERIFIED**, claim-accuracy 3/3
   - `implementation-plan.md` — before/after per change + test command
   - `fix-summary.md` — three changes applied, tests green
   - `security-report.md` — SEC-1 confirmed resolved by reading the new code +
     abuse test; remaining items INFO only
   - `test-report.md` — FIRST self-check + run result

6. **Applied the fixes** to `src/` and **generated 56 unit tests** for the
   changed code (`tests/`), covering the reconciliation invariant, the
   empty-input edge, and an abuse test proving the `eval` exploit no longer
   runs. Coverage of the app package: 100%.

7. **Wrote the single-command runner** (`run_pipeline.py` + `.sh`/`.ps1` +
   `npm run pipeline`). It orders the stages and auto-loads each agent's
   declared skill. Default `--check` mode verifies all agents/skills/artifacts
   and runs the tests offline (gradeable without an API key); `--live` invokes
   the `claude` CLI per stage.

8. **Verified** locally and in Docker (`python:3.12-slim`): pipeline check
   passes, 56 tests green in both environments. Captured screenshots via
   Playwright.

## Notable decisions

- **Model routing by task type** — strong models for judgement (verify research
  truth, hunt vulnerabilities), fast models for structured execution (apply a
  plan, scaffold tests). Documented per agent + summarised in the README.
- **Committed = fixed, before = documented** — the repo ships the resolved app
  with passing tests; the seeded bugs and their exact pre-fix snippets live in
  `bug-context.md` and the artifacts, so before/after is fully reconstructable.
- **Offline-reproducible pipeline** — grading shouldn't require an API key, so
  the default runner mode validates the agentic outputs and re-runs the tests
  deterministically; the live agentic path is available behind `--live`.

## Not claimed

- The pipeline's artifacts were produced by the assistant performing each
  agent's role in this session, guided by the committed agent definitions and
  skills; `--live` re-runs them through the `claude` CLI but needs a key.
- This file is a transcript, not a screenshot of the Claude Code window.
