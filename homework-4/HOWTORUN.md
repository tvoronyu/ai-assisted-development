# ▶️ How to Run

## 🔧 Вимоги

- Python ≥ 3.11
- pip
- bash
- Claude Code CLI (для запуску конвеєра)

## 📦 Встановлення

```bash
cd homeworks/homework-4
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 🚀 Запуск sample CLI (Expense Tracker)

```bash
# Додати витрату
python3 src/expense_tracker.py add "Coffee" 3.5 --category food

# Список
python3 src/expense_tracker.py list

# Аґрегати
python3 src/expense_tracker.py summary

# Видалити
python3 src/expense_tracker.py delete 1

# Експорт
python3 src/expense_tracker.py export ./out.csv
```

## 🤖 Запуск 4-агентного конвеєра

Однією командою:

```bash
./run-pipeline.sh
```

Послідовність кроків (автоматично):

1. **Bug Researcher** (sonnet-4-6) → `context/bugs/expense-tracker/research/codebase-research.md`
2. **Research Verifier** (opus-4-7) → `context/bugs/expense-tracker/research/verified-research.md`
3. **Bug Planner** (sonnet-4-6) → `context/bugs/expense-tracker/implementation-plan.md`
4. **Bug Fixer** (haiku-4-5) → `context/bugs/expense-tracker/fix-summary.md` (+ змінені файли в `src/`)
5. **Security Verifier** (opus-4-7) → `context/bugs/expense-tracker/security-report.md`
6. **Unit Test Generator** (sonnet-4-6) → нові тести в `tests/` + `context/bugs/expense-tracker/test-report.md`

## 🧪 Тестування

```bash
pytest
# або з coverage:
pytest --cov=src --cov-report=term-missing
```

## 🧹 Lint

```bash
ruff check src/ tests/
ruff format src/ tests/
```

## 🛑 Зупинка

`Ctrl+C` під час будь-якого кроку конвеєра.
