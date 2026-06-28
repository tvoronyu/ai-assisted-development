# Specification — AI-Powered Multi-Agent Banking Pipeline

> **Project**: Homework 6 Capstone
> **Author**: Taras Voroniuk
> Produced by **Agent 1 (Specification)** via the `/write-spec` skill.

---

## 1. High-Level Objective

Build a file-based multi-agent pipeline that validates raw bank transactions, scores them for fraud risk, and produces an auditable settlement/summary report — using precise decimal arithmetic and ISO-standard data throughout.

---

## 2. Mid-Level Objectives

Concrete, testable requirements:

1. **Validation** — Every transaction is checked for required fields, a positive `Decimal` amount, and an ISO 4217 currency code; invalid records are rejected with a machine-readable `reason` and written to `shared/results/`.
2. **Fraud scoring** — Transactions above **$10,000** are flagged for review with a numeric `risk_score`; off-hours (00:00–05:59 UTC) and cross-border activity raise the score.
3. **Reporting** — A single `pipeline-summary.json` (and human-readable report) aggregates totals: processed, validated, rejected, flagged, and total settled amount per currency.
4. **Auditability** — Every agent operation is logged with an ISO 8601 timestamp, the agent name, the transaction ID, and the outcome.
5. **Privacy** — Account numbers and account holder names are treated as PII and are never written to logs in plaintext (masked, e.g. `ACC-****1001`).

---

## 3. Implementation Notes

- **Monetary values**: parse and compute amounts with `decimal.Decimal` (never `float`); quantize to 2 places using `ROUND_HALF_UP`.
- **Currency codes**: validate against the ISO 4217 set (USD, EUR, GBP, JPY, …). `XYZ` and unknown codes are rejected.
- **Timestamps**: all input and log timestamps are ISO 8601 / RFC 3339 (`...Z`, UTC).
- **Logging / audit trail**: structured line per event — `timestamp | agent | transaction_id | outcome`. PII masked.
- **Message protocol**: agents communicate by reading/writing JSON message files through `shared/` subdirectories; a message follows the standard envelope (`message_id`, `timestamp`, `source_agent`, `target_agent`, `message_type`, `data`).
- **Isolation**: the pipeline must be runnable against a temporary `shared/` root so tests do not touch real run artifacts.

---

## 4. Context

**Beginning state**
- `sample-transactions.json` — 8 raw transaction records (includes deliberate edge cases: high-value wire transfers, an off-hours transaction, an invalid currency `XYZ`, and a negative amount).

**Ending state**
- `shared/results/` — one outcome file per transaction (validated / rejected / flagged) plus `pipeline-summary.json`.
- A pipeline summary report printed by the integrator.
- Test coverage **≥ 90%** (hard gate at 80%).

---

## 5. Low-Level Tasks

One entry per agent (the actual pipeline the meta-agents produce).

```
Task: Transaction Validator
Prompt: "Create agents/transaction_validator.py. Read a transaction message from shared/input/,
         validate required fields (transaction_id, amount, currency, timestamp, source_account,
         destination_account), ensure amount is a positive decimal.Decimal, and currency is a valid
         ISO 4217 code. On success emit a 'validated' message to shared/output/ for the fraud
         detector; on failure write a 'rejected' result with a reason to shared/results/. Support a
         --dry-run flag that validates sample-transactions.json without moving files."
File to CREATE: agents/transaction_validator.py
Function to CREATE: validate_transaction(message: dict) -> dict
Details: Rejects missing fields, non-positive amounts, and unknown currencies (e.g. TXN006 'XYZ',
         TXN007 '-100.00'). Uses Decimal for amount parsing. Masks PII in logs.
```

```
Task: Fraud Detector
Prompt: "Create agents/fraud_detector.py. Read 'validated' messages from shared/output/, compute a
         risk_score: +50 if amount > 10000, +20 if timestamp hour is 00–05 UTC, +15 if metadata.country
         is non-US (cross-border). Flag for review when amount > 10000 or risk_score >= 50. Emit a
         scored message to shared/output/ for the reporting agent."
File to CREATE: agents/fraud_detector.py
Function to CREATE: score_transaction(message: dict) -> dict
Details: Flags TXN002 ($25k) and TXN005 ($75k); raises score for off-hours TXN004 (02:47) and
         cross-border DE/GB records. Deterministic, integer score with reason list.
```

```
Task: Reporting Agent
Prompt: "Create agents/reporting_agent.py. Consume all per-transaction outcomes from shared/results/
         and scored messages, then write shared/results/pipeline-summary.json with totals: processed,
         validated, rejected, flagged, settled amount per currency (Decimal as string). Also return a
         human-readable text summary."
File to CREATE: agents/reporting_agent.py
Function to CREATE: build_summary(results: list[dict]) -> dict
Details: Aggregates final outcomes. Amounts summed with Decimal and serialized as strings to preserve
         precision. Feeds the MCP resource pipeline://summary.
```

```
Task: Integrator / Orchestrator
Prompt: "Create integrator.py. Set up shared/ directories, load sample-transactions.json, wrap each
         record in the standard message envelope, drop into shared/input/, then run validator ->
         fraud_detector -> reporting_agent in order. Print a final summary and ensure every input
         transaction has a corresponding file in shared/results/."
File to CREATE: integrator.py
Function to CREATE: run_pipeline(transactions_path: str, shared_root: str) -> dict
Details: Sequential, deterministic orchestration. Returns the summary dict for tests and the MCP server.
```
