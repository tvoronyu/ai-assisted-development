# ▶️ How to Run

## 🔧 Вимоги

- Python >= 3.12
- pip + venv
- (Опційно) Node.js >= 18 — лише для запуску context7 MCP через `npx`

## 📦 Встановлення

```bash
cd homeworks/homework-6
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> Секрети/`.env` не потрібні — пайплайн працює лише з локальними файлами.

## 🚀 Запуск пайплайну

```bash
source .venv/bin/activate
python integrator.py
```

Очікуваний результат:
- 8 транзакцій оброблено: **6 validated**, **2 rejected** (TXN006 — валюта `XYZ`, TXN007 — відʼємна сума),
  **2 flagged** (TXN002 $25k, TXN005 $75k).
- Результати: `shared/results/TXN###.json` (по одному на транзакцію) + `shared/results/pipeline-summary.json`.
- Settled: `USD 114699.99`, `EUR 500.00`.

## ✅ Лише валідація (dry-run)

```bash
python agents/transaction_validator.py --dry-run
# -> таблиця transaction_id | valid | reason; рядок "Total: 8 | Valid: 6 | Invalid: 2"
```

## 🧪 Тести і покриття

```bash
source .venv/bin/activate
python -m pytest --cov --cov-report=term-missing      # 142 тести, ~91%
python -m pytest --cov --cov-fail-under=80            # імітація coverage-gate (exit ≠ 0 при <80%)
```

## 🔌 MCP-сервери

`mcp.json` конфігурує обидва сервери:

```bash
# Власний FastMCP-сервер (stdio)
python mcp/server.py

# context7 (потребує Node.js)
npx -y @upstash/context7-mcp@latest
```

Інструменти власного сервера: `get_transaction_status(transaction_id)`, `list_pipeline_results()`,
ресурс `pipeline://summary`. Перед запитами хоча б раз виконайте пайплайн, щоб зʼявилися результати.

## 🪝 Coverage-gate hook (блокує push при coverage < 80%)

```bash
# Увімкнути git-хук у репозиторії
git config core.hooksPath .githooks

# Перевірити вручну
.githooks/pre-push
```

Дубль як Claude Code hook налаштовано в `.claude/settings.json` (`PreToolUse` на `git push`).

## 🧰 Slash-команди (Claude Code)

- `/write-spec` — згенерувати специфікацію за шаблоном
- `/run-pipeline` — запустити пайплайн і показати підсумок
- `/validate-transactions` — dry-run валідація

## 🛑 Зупинка

MCP-сервер зупиняється `Ctrl+C`. Пайплайн і тести завершуються самі.
