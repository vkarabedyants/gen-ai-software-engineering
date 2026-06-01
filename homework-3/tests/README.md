# Specification-validation tests

HW3 is a **specification-only** deliverable — it ships no feature code, so
there is no application to unit-test. Instead this suite validates the
**specification package itself**: the checks a reviewer would otherwise run by
hand are made executable here.

```bash
cd homework-3
pip install pytest
python -m pytest tests -v        # 38 passed
```

## What the suite proves

| File | Asserts |
|------|---------|
| `test_deliverables.py` | all four required deliverables (+ both AI-rule files) exist and are non-trivial |
| `test_spec_structure.py` | every required layer/section from the rubric table is present; scope boundary, beginning/ending context, state machine + terminal state, impl-notes coverage |
| `test_traceability.py` | MO-1..MO-7 defined; **every objective is served by ≥1 task**; every task has Serves + Acceptance Criteria + Create/Update; no task references an undefined objective; each task has ≥2 checkable AC items; NFR-1..NFR-13 defined; critical NFRs are actually used |
| `test_cross_cutting.py` | edge cases (≥15, contiguous, with compliance-implication column), verification matrix covers every MO + names test categories + reconciliation, performance budgets use p99/p50/ms + throughput + labelled assumed targets + cursor pagination |
| `test_fintech_rules.py` | agents.md + AI rules encode every FinTech non-negotiable; Definition-of-Done checklist; **no real PAN-shaped number (13–19 digits) in any document**; "never float" stated consistently |
| `test_readme_consistency.py` | README links all deliverables, has required sections, justifies perf targets, maps best practices to spec IDs, declares no-code, names author + tools |

## Why this is the right test for a spec

The graded property of HW3 is *traceability and completeness*, not runtime
behavior. These tests fail loudly if, for example, a future edit adds an
objective with no task, drops an acceptance criterion, leaks a PAN into a doc,
or removes the compliance column from the edge-case table — i.e. they protect
exactly the qualities the rubric rewards.
