# Bug Context — Expense Tracker CLI

Опис **навмисно посіяних** проблем у `src/` для демонстрації роботи 4-агентного конвеєра.

## Sample Application

- **Type**: Python CLI
- **Entry point**: `src/expense_tracker.py`
- **Storage**: JSON-файл (`~/.expense_tracker.json` за замовчуванням, можна перевизначити `--db`)
- **Commands**: `add`, `list`, `summary`, `delete`, `export`

## Seeded Issues (3)

### Bug #1 — Off-by-one in `delete_expense`

- **Type**: Logic error (off-by-one / index vs ID confusion)
- **File**: `src/commands.py` — функція `delete_expense`
- **Симптом**: користувач викликає `delete <id>`, але видаляється інша витрата (та, що знаходиться на позиції `id` у списку, а не та, що має `id == <id>`).
- **Очікувана поведінка**: знайти витрату з `expense["id"] == expense_id` і видалити **саме її**; якщо нема — повернути `False`.
- **Фактична поведінка**: код використовує `expenses.pop(expense_id)` — трактує `expense_id` як індекс масиву (0-based), що дає off-by-one і неправильно видаляє витрату після того, як хтось вже видаляв попередні.
- **Як відтворити**:
  ```bash
  python3 src/expense_tracker.py --db /tmp/demo.json add "A" 1.0
  python3 src/expense_tracker.py --db /tmp/demo.json add "B" 2.0
  python3 src/expense_tracker.py --db /tmp/demo.json add "C" 3.0
  python3 src/expense_tracker.py --db /tmp/demo.json delete 2
  # Очікуємо: лишились A (id=1) і C (id=3)
  # Фактично: лишились A (id=1) і B (id=2) — видалили C через pop(2)
  ```

### Bug #2 — ZeroDivisionError in `summary`

- **Type**: Runtime error (division by zero on empty input)
- **File**: `src/commands.py` — функція `summary`
- **Симптом**: виклик `summary` на порожній БД (або одразу після видалення всіх витрат) падає з `ZeroDivisionError: division by zero`.
- **Очікувана поведінка**: повернути `{"categories": {}, "total": 0.0, "average": 0.0, "count": 0}` без падіння.
- **Фактична поведінка**: код обчислює `average = total / count`, не перевіряючи `count > 0`.
- **Як відтворити**:
  ```bash
  python3 src/expense_tracker.py --db /tmp/empty.json summary
  # Traceback ... ZeroDivisionError: division by zero
  ```

### Security Issue #1 — Path Traversal в `export_to_file`

- **Severity**: HIGH
- **Type**: Path Traversal / Arbitrary File Write
- **File**: `src/commands.py` — функція `export_to_file`
- **Опис вразливості**: `filepath` з CLI передається у `open(filepath, "w")` без жодної санітизації. Користувач може передати `../../../etc/test.csv` або абсолютний шлях у системні директорії — і `export` запише туди CSV (з правами процесу).
- **Потенційний вплив**: перезапис довільних файлів у файловій системі, в які процес має write-доступ. У контейнері з невірно сконфігурованими правами — можливе DoS або privilege escalation за рахунок перезапису конфігів.
- **Як експлуатувати** (PoC):
  ```bash
  # Записати CSV у директорію поза cwd
  python3 src/expense_tracker.py export "../../tmp/escaped.csv"
  ls -la ../../tmp/escaped.csv  # файл існує
  ```
- **Очікуване виправлення**: обмежити запис лише в межах cwd або заздалегідь визначеного каталогу; резолвити шлях через `Path.resolve()` і перевіряти, що він всередині дозволеного префіксу.

## Очікувані виходи конвеєра

| Артефакт | Створює |
|----------|---------|
| `research/codebase-research.md` | Bug Researcher |
| `research/verified-research.md` | Research Verifier |
| `implementation-plan.md` | Bug Planner |
| `fix-summary.md` | Bug Fixer |
| `security-report.md` | Security Verifier |
| `test-report.md` | Unit Test Generator |
