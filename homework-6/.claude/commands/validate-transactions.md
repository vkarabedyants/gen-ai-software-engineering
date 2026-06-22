---
description: Validate all transactions in sample-transactions.json without processing them.
argument-hint: "(no arguments)"
allowed-tools: "Bash(python *) Read"
---

Validate all transactions in `sample-transactions.json` without running the full
pipeline (no fraud scoring, no settlement).

Steps:
1. Run the validator in dry-run mode: `python agents/transaction_validator.py --dry-run`.
2. Report: total count, valid count, invalid count, and the reason for each rejection.
3. Show the result table.

Validation table:

!`python agents/transaction_validator.py --dry-run`
