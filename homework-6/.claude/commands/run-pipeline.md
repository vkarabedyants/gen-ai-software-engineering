---
description: Run the multi-agent banking pipeline end-to-end and summarize results.
argument-hint: "(no arguments)"
allowed-tools: "Bash(python *) Read Glob"
---

Run the multi-agent banking pipeline end-to-end.

Steps:
1. Check that `sample-transactions.json` exists; if not, stop and report it.
2. Clear the `shared/` directories (the integrator does this automatically on start).
3. Run the pipeline: `python integrator.py`.
4. Show a summary of results from `shared/results/` (read `pipeline-summary.txt`).
5. Report any transactions that were rejected and why, and any held for review.

Current run summary:

!`python integrator.py`
