# 🏦 Homework 6: AI-Powered Multi-Agent Banking Pipeline (Capstone)

> **Created by**: Taras Voroniuk
> **Date Submitted**: 2026-06-22
> **AI Tools Used**: Claude Code (Opus + Haiku sub-agents), context7 MCP

---

## 📋 Огляд проєкту

Фінальний капстоун складається з **двох рівнів**. Перший — **чотири мета-агенти** (AI/automation
воркфлоу), які *створюють* систему обробки транзакцій: один пише специфікацію, другий — код, третій —
тести з coverage-gate, четвертий — документацію. Другий рівень — **сам результат**: робочий
**multi-agent banking pipeline**, у якому три кооперуючі агенти спілкуються через JSON-файли в
спільних директоріях `shared/`.

Пайплайн читає сирі транзакції з `sample-transactions.json`, **валідує** їх (поля, сума, ISO 4217
валюта), **оцінює ризик шахрайства** (high-value, нічні, cross-border), формує **підсумковий звіт** у
`shared/results/` і робить результати доступними через **власний MCP-сервер**. Усі грошові суми
рахуються через `decimal.Decimal` (ніколи `float`), час — ISO 8601 UTC.

**Stack:** Python 3.12 · stdlib + FastMCP · pytest/pytest-cov · ruff
**Storage:** файлова комунікація через `shared/{input,processing,output,results}` (JSON-повідомлення)

---

## 🤖 Мета-агенти (deliverables)

| Мета-агент | Роль | «Плюс» |
|------------|------|--------|
| **Agent 1 — Specification** | Створює `specification.md` за шаблоном | Skill `/write-spec` |
| **Agent 2 — Code generation** | Генерує код пайплайну | MCP **context7** (2+ запити в `research-notes.md`) |
| **Agent 3 — Unit tests** | Тести + coverage gate | **Hook** блокує push при coverage < 80% |
| **Agent 4 — Documentation** | README і документація | Містить імʼя автора (**Created by**) |

## 🧩 Runtime-агенти (створена система)

- **`transaction_validator`** — перевіряє обовʼязкові поля, додатню `Decimal`-суму та ISO 4217 валюту;
  валідні → `shared/output/`, відхилені → `shared/results/` з причиною.
- **`fraud_detector`** — рахує `risk_score`: `+50` high-value (>$10k), `+20` нічна (00–05 UTC),
  `+15` cross-border (country ≠ US); прапорець `flagged` при >$10k або score ≥ 50.
- **`reporting_agent`** — агрегує всі outcome-и у `shared/results/pipeline-summary.json`
  (totals + settled-by-currency) і текстовий звіт; живить MCP-ресурс `pipeline://summary`.
- **`integrator`** — оркестратор: готує `shared/`, завантажує транзакції, запускає агентів послідовно.

---

## 🏛️ Архітектура пайплайну

```
 sample-transactions.json
          │
          ▼
   ┌─────────────┐  input/   ┌────────────────────┐ output/ ┌────────────────┐ output/ ┌─────────────────┐
   │ integrator  │ ────────▶ │ transaction_       │ ──────▶ │ fraud_detector │ ──────▶ │ reporting_agent │
   │ (orchestr.) │           │ validator          │         │ (risk score)   │         │ (summary)       │
   └─────────────┘           └────────────────────┘         └────────────────┘         └─────────────────┘
                                   │ reject                        │ scored                    │ summary
                                   ▼                               ▼                           ▼
                              shared/results/  ◀──────────────────────────────────────────────┘
                              (TXN###.json per transaction  +  pipeline-summary.json)
                                          ▲
                                          │  query
                                ┌───────────────────────┐
                                │  MCP server (FastMCP)  │  get_transaction_status / list_pipeline_results
                                │  resource pipeline://  │  + resource pipeline://summary
                                └───────────────────────┘
```

Кожен агент: читає JSON-повідомлення → обробляє → пише результат у наступну теку. Формат конверта:
`message_id`, `timestamp`, `source_agent`, `target_agent`, `message_type`, `data`.

---

## ✨ Реалізовані фічі

### Required
- [x] **Task 1 — Agent 1 (Specification)**: `specification.md` (5 секцій + Low-Level Tasks), `agents.md`, skill `/write-spec`.
- [x] **Task 2 — Agent 2 (Pipeline)**: 3 кооперуючі агенти + `integrator.py`, файлова комунікація, `research-notes.md` (2 context7-запити).
- [x] **Task 3 — Agent 3 (Skills & Hooks)**: skills `/run-pipeline`, `/validate-transactions`; coverage-gate hook (git `pre-push` + `.claude/settings.json`).
- [x] **Task 4 — MCP**: `mcp.json` (context7 + pipeline-status) + власний FastMCP-сервер `mcp/server.py`.
- [x] **Task 5 — Agent 4 (Tests & Docs)**: 142 тести, README з імʼям та ASCII-діаграмою, `HOWTORUN.md`.

### Тести
- Фреймворк: **pytest + pytest-cov** (ізоляція через `tmp_path`).
- **142 тести**, покриття **91%** (gate ≥ 80%): `base.py`, `fraud_detector.py`, `reporting_agent.py` — 100%; CLI-входи (`main`) виконуються в окремих процесах і не враховуються метрикою.

---

## 📚 Reference

### Slash-команди (skills)
| Команда | Дія |
|---------|-----|
| `/write-spec` | Генерує `specification.md` за шаблоном (Agent 1) |
| `/run-pipeline` | Запускає пайплайн end-to-end і показує підсумок |
| `/validate-transactions` | Dry-run валідація без обробки |

### MCP (`mcp.json`)
| Сервер | Призначення |
|--------|-------------|
| `context7` | Пошук документації бібліотек під час генерації коду |
| `pipeline-status` | Власний FastMCP: `get_transaction_status`, `list_pipeline_results`, ресурс `pipeline://summary` |

### CLI
```bash
python integrator.py                                  # повний пайплайн
python agents/transaction_validator.py --dry-run      # лише валідація
python mcp/server.py                                  # MCP-сервер (stdio)
```

---

## 🤖 Використання AI

### Ключові промпти
1. **Discover/Plan** — Opus проаналізував `TASKS.md` і `sample-transactions.json`, виділив edge-кейси
   (XYZ-валюта, відʼємна сума, нічна/cross-border) і склав фазовий план.
2. **Спеку писав Opus сам** — `specification.md`, `agents.md`, skill `/write-spec` (проєктна основа для рев'ю коду).
3. **Код пайплайну** — делеговано Haiku-агенту (`code-implementer`) з пофайловим спеком: `base.py`,
   3 агенти, `integrator.py`. Stdlib-only, `Decimal`, message-envelope протокол.
4. **Тести** — делеговано Haiku-агенту: ціль ≥90% по `agents/` + `integrator.py`, ізоляція через `tmp_path`.

### Що перевірив/виправив вручну (Opus-рев'ю)
- **Баг `now_iso()`**: давав подвійну зону `...+00:00Z` → виправлено на `strftime("%Y-%m-%dT%H:%M:%SZ")`.
- **Назви файлів результатів**: були по `message_id` (uuid) → переведено на `results/{transaction_id}.json`
  (відповідність спеку + тривіальний `get_transaction_status`).
- **Coverage scope**: прибрав `mcp/` (конфлікт імен теки з пакетом `mcp`), додав `integrator` до source.
- **ruff**: автофікс `UP017` (`timezone.utc` → `datetime.UTC`), прибрані unused imports.
- Звірив очікувані результати на sample: USD 114 699.99, EUR 500.00, 2 rejected, 2 flagged.

### Виклики
- **Конфлікт `mcp/` ↔ пакет `mcp`**: локальна тека затіняє встановлений пакет → MCP-сервер не покривається
  юніт-тестами; рішення — smoke-перевірка + скріншот, MCP виключено з coverage.
- **context7 у headless-сесії**: реальні запити/скріншот робляться в інтерактивному Claude Code (див. `research-notes.md`).

---

## 🏛️ Архітектурні рішення

- **Файлова комунікація** через `shared/{input,processing,output,results}` із JSON-конвертами — замість черг/HTTP. Просто, детерміновано, відповідає умові.
- **`decimal.Decimal`** для всіх сум (ніколи `float`), `ROUND_HALF_UP`, серіалізація як рядок.
- **ISO 4217** (валюти) / **ISO 8601** (час). Аудит-лог: `timestamp | agent | transaction_id | outcome`.
- **PII** (рахунки, імена) ніколи не логуються у плейнтексті (`mask_account`).
- **Третій агент = Reporting** — закриває вимогу «pipeline summary report» і живить MCP `pipeline://summary`.
- **Coverage gate** = git `pre-push` (реальне блокування при <80%) + дубль у `.claude/settings.json`.

---

## 📸 Скріншоти

Див. [`docs/screenshots/`](./docs/screenshots/):
- `spec-produced-1.png`, `spec-produced-2.png` — згенерована `specification.md` (5 секцій + Low-Level Tasks)
- `readme-author-1.png`, `readme-author-2.png` — цей README з імʼям автора (**Created by: Taras Voroniuk**) та ASCII-діаграмою
- `pipeline-run-1.png` — повний лог `python integrator.py` (validate → score, відхилення TXN006/TXN007)
- `pipeline-run-2.png` — підсумок прогону (Total 8 / Validated 6 / Rejected 2 / Flagged 2; USD 114699.99, EUR 500.00)
- `test-coverage.png` — звіт покриття (142 тести, **91%**, gate ≥ 80%)
- `skill-run-pipeline.png` — виконання skill `/run-pipeline`
- `hook-trigger.png` — спрацювання coverage-gate hook (блокування push)
- `mcp-interaction-1.png` — виклик власного MCP-інструмента `get_transaction_status(TXN001)`
- `mcp-interaction-2.png` — context7-запит `fastmcp` (документація FastMCP для Agent 2)

---

## ▶️ Як запустити

Див. [HOWTORUN.md](./HOWTORUN.md).

---

<div align="center">

*Виконано в межах курсу GenAI and Agentic AI for Software Engineering.*

</div>
