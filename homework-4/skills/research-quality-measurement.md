---
name: research-quality-measurement
description: Defines the quality levels the Bug Research Verifier assigns to a
  codebase-research document, and the rubric for choosing a level. Used when
  writing verified-research.md.
---

# Skill: Research Quality Measurement

This skill gives the **Bug Research Verifier** a consistent vocabulary and
rubric for rating how trustworthy a `codebase-research.md` document is. The
verifier **must** apply this skill and record the chosen level in
`verified-research.md`.

## Quality levels

| Level | Label | Meaning |
|-------|-------|---------|
| **Q4** | `VERIFIED` | Every file:line reference resolves and every quoted snippet matches source byte-for-byte. Root cause is correctly identified. Zero discrepancies. Safe to plan a fix directly. |
| **Q3** | `SOUND` | All references resolve; ≤ 1 minor snippet/line drift (e.g. line number off by ≤ 2 due to edits) that does not change meaning. Root cause correct. Plan may proceed with a note. |
| **Q2** | `NEEDS_REVISION` | Some references resolve but ≥ 1 material discrepancy: a snippet that does not match, a wrong line, or an unproven root-cause claim. Research must be corrected before planning. |
| **Q1** | `UNRELIABLE` | Multiple broken references or fabricated snippets; root cause unsupported. Do not plan from this; send back for re-research. |

## Scoring rubric (how to choose the level)

For each claim in the research document, classify it:

- **Resolved + exact** — file exists, line matches, snippet identical.
- **Resolved + drift** — file exists, content present but line number or
  whitespace differs without changing meaning.
- **Broken** — file or line missing, or snippet does not appear in source.
- **Unsupported** — a root-cause / behavioral claim with no evidence.

Then:

1. Any **fabricated** snippet (claimed but absent) ⇒ at most **Q2**, and if ≥ 2
   ⇒ **Q1**.
2. Any **broken** reference ⇒ at most **Q2**.
3. Only **drift**, ≤ 1 instance, nothing material ⇒ **Q3**.
4. All exact, root cause supported ⇒ **Q4**.

Compute a **claim accuracy ratio** = `(resolved+exact) / (total claims)` and
report it as supporting evidence for the level.

## Required output sections in `verified-research.md`

The verifier must produce these sections, in order:

1. **Verification Summary** — overall `pass` / `fail`, and **Research Quality**
   as one of `Q4 VERIFIED` … `Q1 UNRELIABLE`, plus the claim-accuracy ratio.
2. **Verified Claims** — table: claim, file:line, exact/drift, evidence.
3. **Discrepancies Found** — table: claim, problem (broken/fabricated/
   unsupported), severity, suggested correction. "None" if empty.
4. **Research Quality Assessment** — the chosen level **with reasoning** that
   cites the rubric rules above.
5. **References** — every file:line the verifier independently confirmed.

## Pass/fail gate

- `pass` requires **Q3 or better**. `Q2`/`Q1` ⇒ `fail`, and the Bug Planner
  must not consume the research until it is re-verified at `Q3+`.
