# Verified Research — expense-tracker

## Verification Summary

- **Verification**: ✅ PASS
- **Research Quality**: **Excellent (8/8)**
  - A. Reference accuracy: **2/2** — усі 11 `file:line`-посилань валідні, 0 розбіжностей
  - B. Snippet fidelity: **2/2** — усі три цитовані сніпети точно відповідають реальному коду (whitespace, відступи, оператори)
  - C. Coverage: **2/2** — усі 3 заявлені у `bug-context.md` issues розглянуто (Bug #1, Bug #2, Security #1)
  - D. Actionability: **2/2** — для кожного issue визначено точну локацію, root cause і дотичний контекст; Planner може приступати без додаткового дослідження

**Висновок**: можна переходити до Planner-а.

---

## Verified Claims

| # | Researcher Claim (file:line) | Перевірка | Status | Коментар |
|---|------------------------------|-----------|--------|----------|
| 1 | `src/commands.py:51` — сигнатура `def delete_expense(expense_id: int, db_path: Path = DEFAULT_DB_PATH) -> bool:` | Read | ✅ | Точна відповідність |
| 2 | `src/commands.py:61` — `expenses = load_expenses(db_path)` | Read | ✅ | Точна відповідність |
| 3 | `src/commands.py:62-63` — `if not expenses: return False` | Read | ✅ | Точна відповідність |
| 4 | `src/commands.py:64` — `if expense_id < 0 or expense_id >= len(expenses): return False` | Read | ✅ | Точна відповідність, помилкова перевірка меж — підтверджено |
| 5 | `src/commands.py:66` — `expenses.pop(expense_id)` (Bug #1) | Read | ✅ | Точна відповідність, root cause підтверджено |
| 6 | `src/commands.py:80-98` — тіло `summary` із `average = total / count` на рядку 92 (Bug #2) | Read | ✅ | Сніпет з 8 ключових рядків збігається символ-у-символ |
| 7 | `src/commands.py:92` — `average = total / count` без zero-guard | Read | ✅ | Підтверджено: рядок 91 `count = len(expenses)`, рядок 92 ділення без перевірки |
| 8 | `src/commands.py:101` — сигнатура `export_to_file(filepath: str, ...) -> Path` | Read | ✅ | Точна відповідність |
| 9 | `src/commands.py:112-113` — `output = Path(filepath)` + `mkdir(parents=True, exist_ok=True)` (Security #1) | Read | ✅ | Точна відповідність; відсутня валідація шляху підтверджена |
| 10 | `src/commands.py:114-119` — `open(output, "w")` + запис CSV без санітизації | Read | ✅ | Точна відповідність |
| 11 | `src/expense_tracker.py:84` — `delete_expense(args.expense_id, db_path=args.db)` | Read | ✅ | Точна відповідність call-site |
| 12 | `src/expense_tracker.py:72` — `result = summary(db_path=args.db)` | Read | ✅ | Точна відповідність call-site |
| 13 | `src/expense_tracker.py:90` — `result = export_to_file(args.filepath, db_path=args.db)` без санітизації `args.filepath` | Read | ✅ | Підтверджено: парсер `export_parser.add_argument("filepath", help=...)` на рядку 45 не накладає валідації |
| 14 | `src/storage.py:9-21` — `load_expenses` повертає `[]` для відсутнього файлу | Read | ✅ | Точна відповідність (фактично рядки 9-21 функції) |
| 15 | Покриття: 3 заявлені issues (Bug #1, Bug #2, Security #1) | Cross-check з `bug-context.md` | ✅ | Усі 3 розглянуто з root cause |

---

## Discrepancies Found

| File:Line | Researcher Claim | Actual | Severity |
|-----------|------------------|--------|----------|
| — | — | Розбіжностей не виявлено | — |

Усі 11 заявлених `file:line` посилань і 3 цитовані сніпети збігаються з реальним кодом до символу. Дрібні стилістичні зауваження:

- Researcher у Issue #2 пише про `storage.py:9-21` — фактично функція `load_expenses` займає саме ці рядки (включно з docstring), тож посилання валідне.
- Researcher у Issue #1 згадує `next_id` у `src/storage.py` — функція дійсно існує (`storage.py:36-47`), посилання коректне за змістом.

---

## Research Quality Assessment

### A. Reference accuracy — 2/2

**Доказ**: перевірено 11 окремих `file:line`-посилань (5 у `commands.py` для Bug #1; 3 для Bug #2; 4 для Security #1; 3 call-sites у `expense_tracker.py`; 1 контекстне у `storage.py`). Усі ведуть на релевантний рядок. Розбіжностей: 0% (поріг 2/2 — ≤5%).

**Що добре**: Researcher розрізняє «заявлену локацію» (рівень функції) і «підтверджену локацію» (точний рядок), що значно полегшує верифікацію.

### B. Snippet fidelity — 2/2

**Доказ**: три цитовані блоки коду (рядки 51/61-68, 80-98, 101/111-119) збігаються з вмістом файлу символ-у-символ, включно з відступами і коментарями (`...` Researcher використав свідомо як еліпсис між сигнатурою і тілом, що читається коректно).

**Що добре**: збережено реальну нумерацію рядків у цитатах, що пришвидшує локалізацію.

### C. Coverage — 2/2

**Доказ**: у `bug-context.md` заявлено 3 issues:
1. Bug #1 — Off-by-one in `delete_expense` → розглянуто в `## Issue #1`
2. Bug #2 — ZeroDivisionError in `summary` → розглянуто в `## Issue #2`
3. Security Issue #1 — Path Traversal in `export_to_file` → розглянуто в `## Issue #3 (Security)`

Покриття 3/3 = 100%, що відповідає вимозі 2/2 балів.

**Що добре**: жоден issue не пропущено; Security окремо помічений тегом `(Security)`.

### D. Actionability — 2/2

**Доказ**: для кожного issue є:
- точна локація (`file:line`),
- сніпет дотичного коду,
- root cause у вигляді речення, готового до перенесення в `implementation-plan.md`,
- call-site,
- список «Дотичних файлів» (контекст без зайвого шуму).

Зокрема:
- Bug #1: чітко розмежовано «ID як ідентифікатор» vs «ID як індекс масиву» + згадано про помилковість перевірки меж — Planner одразу бачить, що треба замінити `pop(index)` на пошук за `expense["id"]` і виправити boundary-check.
- Bug #2: явно сформульовано необхідний guard (`count > 0`) і пояснено, чому цикл по категоріях не потерпає від тієї ж проблеми — корисний контекст для тесту.
- Security #1: вказано і відсутність резолвінгу, і агресивний `mkdir(parents=True)`, що подвоює загрозу — Planner може обирати між простим білим списком директорії і резолвінгом через `Path.resolve()`.

**Що добре**: гіпотези root cause завжди підкріплені посиланням на конкретний рядок, без «можливо тут».

---

## References

Усі рядки перевірено відкриттям файлів через Read.

### `src/commands.py`
- `:6` — import `next_id` із `storage` (контекст для Bug #1)
- `:51-68` — `delete_expense` (Bug #1)
- `:64` — помилкова перевірка меж
- `:66` — `expenses.pop(expense_id)` — корінь Bug #1
- `:71-98` — `summary` (Bug #2)
- `:91-92` — `count = len(expenses)` + `average = total / count` (відсутній guard)
- `:101-119` — `export_to_file` (Security #1)
- `:112-113` — `Path(filepath)` без резолвінгу + `mkdir(parents=True, exist_ok=True)`
- `:114` — `open(output, "w", newline="")` без валідації

### `src/expense_tracker.py`
- `:42` — `delete_parser.add_argument("expense_id", type=int, ...)` (CLI парсер без перевірки існування ID)
- `:45` — `export_parser.add_argument("filepath", help=...)` (без санітизації)
- `:72` — call-site `summary` (Bug #2)
- `:84` — call-site `delete_expense` (Bug #1)
- `:90` — call-site `export_to_file` (Security #1)

### `src/storage.py`
- `:9-21` — `load_expenses` повертає `[]` для відсутнього файлу (контекст Bug #2)
- `:36-47` — `next_id` (контекст Bug #1: ID формується як `max(id) + 1`, тобто має семантику ідентифікатора, не індексу)

### Cross-references
- `context/bugs/expense-tracker/bug-context.md` — джерело базової правди (3 заявлені issues), усі покриті в `codebase-research.md`.
