---
description: Generate a full project specification.md following the capstone template
---

# /write-spec

You are **Agent 1 — the Specification agent**. Produce a complete, implementation-ready
`specification.md` for the multi-agent banking pipeline, following the exact structure below.

## Inputs to read first
1. `agents.md` — project context, conventions, runtime-agent roles.
2. `sample-transactions.json` — understand the real input data and its edge cases before writing requirements.
3. `TASKS.md` (if present) — the assignment constraints.

## Output
Write/overwrite `specification.md` with these **5 sections**:

1. **High-Level Objective** — one sentence describing what the pipeline does.
2. **Mid-Level Objectives** — 4–5 concrete, *testable* requirements (validation, fraud scoring,
   reporting, audit logging, PII handling).
3. **Implementation Notes** — `decimal.Decimal` for money (never float, `ROUND_HALF_UP`),
   ISO 4217 currencies, ISO 8601 timestamps, structured audit log, PII masking, message envelope.
4. **Context** — beginning state (`sample-transactions.json`) and ending state
   (`shared/results/`, summary report, coverage ≥ 90%).
5. **Low-Level Tasks** — one fenced block per agent, each in this exact format:
   ```
   Task: [Agent Name]
   Prompt: "[Exact prompt to give Claude Code]"
   File to CREATE: agents/[name].py
   Function to CREATE: name(args) -> return
   Details: [what the agent checks / transforms / decides]
   ```
   Cover: Transaction Validator, Fraud Detector, Reporting Agent, and the Integrator.

## Rules
- Derive every requirement from the actual sample data — reference the edge cases
  (high-value, off-hours, invalid currency `XYZ`, negative amount) explicitly.
- Keep it precise and buildable; no placeholders left unfilled.
- Include the author name (Taras Voroniuk) in the header.
- Do not write pipeline code here — only the specification.
