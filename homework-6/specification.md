# 📐 Specification — AI-Powered Multi-Agent Banking Pipeline

**Author:** Victor Karabedyants
**Generated/maintained via:** the `/write-spec` skill (Agent 1).

---

## 1. High-Level Objective

Process a batch of raw bank transactions through a chain of cooperating agents —
**validate → score for fraud → settle** — producing an auditable per-transaction
outcome and a run summary, communicating entirely through JSON message files.

---

## 2. Mid-Level Objectives

1. **Validation** — every transaction is checked for required fields, a
   well-formed amount, sign rules per `transaction_type`, and a valid ISO 4217
   currency; invalid ones are rejected with a reason and never scored or settled.
2. **Fraud scoring** — each validated transaction gets a deterministic additive
   **risk score** from explicit signals (very-high/high value, sub-$10k
   structuring, off-hours, cross-border, wire) mapping to `approve` / `review` /
   `hold`.
3. **Settlement** — approved/reviewed transactions are settled with exact decimal
   fee + net math; `hold` transactions are parked as `held_for_review`.
4. **File-based cooperation** — agents pass standard JSON envelopes through
   `shared/{input,processing,output,results}`; all 8 sample transactions end in
   `shared/results/`.
5. **Auditability** — every agent decision is logged with an ISO 8601 timestamp,
   agent name, transaction id, and outcome; account numbers are masked (PII-safe).

---

## 3. Implementation Notes

- **Money:** parse amounts from **strings** into `decimal.Decimal`, quantized to 2
  places with `ROUND_HALF_UP`. **Never `float`.** (`common/money.py`)
- **Currency:** validated against an ISO 4217 alphabetic-code set; `XYZ` is rejected.
- **Logging:** audit trail = timestamp + agent + transaction_id + outcome
  (`common/audit.py`), written to `shared/results/audit-log.jsonl`.
- **PII:** account numbers and names are sensitive — masked before logging
  (`mask_account`), never written in plaintext.
- **Determinism:** the pipeline is sequential and reproducible (no wall-clock or
  randomness in decisions), so tests assert exact outcomes.

---

## 4. Context

- **Beginning state:** `sample-transactions.json` — 8 raw records, deliberately
  including edge cases (invalid currency `XYZ`, negative refund, `$9999.99`
  structuring signal, `02:47` off-hours + cross-border, $25k/$75k high value).
- **Ending state:** one result envelope per transaction in `shared/results/`, an
  `audit-log.jsonl`, and `pipeline-summary.{json,txt}`; test coverage ≥ 90%
  (achieved: **100%**), with a hook blocking push below 80%.

---

## 5. Low-Level Tasks (one per agent)

```
Task: Transaction Validator
Prompt: "Implement validate_transaction(txn) that rejects missing fields, malformed
         amounts, zero/negative amounts (except refunds), and non-ISO-4217 currency."
File to CREATE: agents/transaction_validator.py
Function to CREATE: validate_transaction(txn: dict) -> dict
Details: Returns {valid, reasons[], status}. CLI --dry-run reports a validity table.
```
```
Task: Fraud Detector
Prompt: "Implement score_transaction(data) with an additive risk model and map the
         score to approve/review/hold."
File to CREATE: agents/fraud_detector.py
Function to CREATE: score_transaction(data: dict) -> dict
Details: Signals: >$50k +50, >$10k +30, 9000-9999.99 +25, off-hours +15,
         cross-border +20, wire +10. Bands: 0-29 low, 30-59 medium, 60+ high.
```
```
Task: Settlement Processor
Prompt: "Implement settle_transaction(data) computing wire fees (0.1%, $1 floor)
         and net amount with ROUND_HALF_UP; do not settle 'hold' transactions."
File to CREATE: agents/settlement_processor.py
Function to CREATE: settle_transaction(data: dict) -> dict
Details: Returns {fee, net_amount, settlement_status}. Refunds keep negative sign.
```
```
Task: Integrator / Orchestrator
Prompt: "Load sample-transactions.json, wrap each record in a message envelope, and
         drive it through validator -> fraud -> settlement, moving files through
         shared/ dirs; write audit log and summary."
File to CREATE: integrator.py
Function to CREATE: run_pipeline(sample_path, base) -> dict
Details: Rejected transactions short-circuit to results. Produces summary + audit.
```
```
Task: Pipeline MCP Server
Prompt: "Expose the pipeline results over MCP with FastMCP."
File to CREATE: mcp/server.py
Function to CREATE: get_transaction_status(transaction_id), list_pipeline_results(),
                    resource pipeline://summary
Details: Reads shared/results/; tested via an in-memory fastmcp.Client.
```
