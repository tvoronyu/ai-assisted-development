# agents.md — Project Context for the Banking Pipeline

> Shared context for all meta-agents (Specification, Code-gen, Tests, Docs) and for the
> runtime pipeline agents. Author: **Taras Voroniuk**.

---

## Project

AI-Powered Multi-Agent Banking Pipeline (Homework 6 Capstone). Four **meta-agents** create a working
**transaction processing system**; the system itself is a chain of cooperating runtime agents that
communicate through JSON files in `shared/`.

## Meta-agents (deliverables)

| Meta-agent | Role | Output |
|------------|------|--------|
| Agent 1 — Specification | Produces `specification.md` from a template | `/write-spec` skill |
| Agent 2 — Code generation | Builds the pipeline (uses MCP context7) | `agents/`, `integrator.py`, `research-notes.md` |
| Agent 3 — Unit tests | Tests + coverage gate (blocks push < 80%) | `tests/`, `pre-push` hook, `settings.json` |
| Agent 4 — Documentation | README + docs (must include author name) | `README.md`, `HOWTORUN.md` |

## Runtime agents (the produced system)

| Agent | Reads | Writes | Responsibility |
|-------|-------|--------|----------------|
| `transaction_validator` | `shared/input/` | `shared/output/` or `shared/results/` | Field/amount/ISO-4217 validation |
| `fraud_detector` | `shared/output/` | `shared/output/` | Risk scoring + flagging |
| `reporting_agent` | `shared/results/` + scored msgs | `shared/results/pipeline-summary.json` | Aggregate summary |
| `integrator` | `sample-transactions.json` | sets up `shared/`, drives the chain | Orchestration |

## Conventions

- **Language**: Python 3.12, stdlib-first; `mcp` for the FastMCP server.
- **Money**: `decimal.Decimal` only, `ROUND_HALF_UP`, 2 dp. Never `float`.
- **Currencies**: ISO 4217 allow-list. **Timestamps**: ISO 8601 UTC.
- **Messages**: standard envelope — `message_id` (uuid4), `timestamp`, `source_agent`,
  `target_agent`, `message_type`, `data`.
- **PII**: mask account numbers/names in any log output.
- **Logging**: `timestamp | agent | transaction_id | outcome`.
- **Tests**: pytest + pytest-cov, isolate `shared/` via `tmp_path`. Gate ≥ 80%, target ≥ 90%.

## Directory map

```
agents/        runtime agents + base helpers
integrator.py  orchestrator
mcp/server.py  FastMCP (get_transaction_status, list_pipeline_results, pipeline://summary)
shared/        input | processing | output | results
tests/         unit + integration
.claude/       commands/ (skills) + settings.json (hooks)
.githooks/     pre-push coverage gate
docs/screenshots/
```

## Edge cases in `sample-transactions.json`

- TXN002 ($25k), TXN005 ($75k) — high-value → fraud flag.
- TXN004 (02:47 UTC, DE) — off-hours + cross-border → higher risk.
- TXN006 (`XYZ`) — invalid currency → reject.
- TXN007 (`-100.00`) — negative amount → reject.
