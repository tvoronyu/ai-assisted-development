# Codebase Research — expense-tracker

## Summary
- Issues investigated: 3
- Files touched: `src/commands.py`, `src/expense_tracker.py`

---

## Issue #1: Off-by-one in `delete_expense`

- **Заявлена локація**: `src/commands.py` — функція `delete_expense`
- **Підтверджена локація**: `src/commands.py:64-66`
- **Функція**: `delete_expense` (рядки 51–68)
- **Сніпет**:
  ```python
  51  def delete_expense(expense_id: int, db_path: Path = DEFAULT_DB_PATH) -> bool:
  ...
  61      expenses = load_expenses(db_path)
  62      if not expenses:
  63          return False
  64      if expense_id < 0 or expense_id >= len(expenses):
  65          return False
  66      expenses.pop(expense_id)
  67      save_expenses(expenses, db_path)
  68      return True
  ```
- **Call-sites**: `src/expense_tracker.py:84` — `delete_expense(args.expense_id, db_path=args.db)`
- **Гіпотеза root cause**: Функція використовує `expense_id` як індекс масиву (`expenses.pop(expense_id)`), тоді як `expense_id` є бізнес-ідентифікатором (`expense["id"]`), що призводить до видалення не тієї витрати: запит `delete 2` видаляє елемент з індексом 2 (третій за рахунком), а не той, у якого `id == 2`. Перевірка меж `expense_id < 0 or expense_id >= len(expenses)` також помилкова — вона накладає обмеження індексу масиву, а не перевіряє існування ID.
- **Дотичні файли**: `src/storage.py` (функції `load_expenses`, `save_expenses`, `next_id` — формують і зберігають `id` як окреме поле словника)

---

## Issue #2: ZeroDivisionError in `summary`

- **Заявлена локація**: `src/commands.py` — функція `summary`
- **Підтверджена локація**: `src/commands.py:92`
- **Функція**: `summary` (рядки 71–98)
- **Сніпет**:
  ```python
  80      expenses = load_expenses(db_path)
  81      categories: dict[str, dict] = {}
  82      for e in expenses:
  83          cat = e["category"]
  84          if cat not in categories:
  85              categories[cat] = {"total": 0.0, "count": 0}
  86          categories[cat]["total"] += e["amount"]
  87          categories[cat]["count"] += 1
  88      for _cat, stats in categories.items():
  89          stats["average"] = stats["total"] / stats["count"]
  90      total = sum(e["amount"] for e in expenses)
  91      count = len(expenses)
  92      average = total / count
  93      return {
  94          "categories": categories,
  95          "total": total,
  96          "average": average,
  97          "count": count,
  98      }
  ```
- **Call-sites**: `src/expense_tracker.py:72` — `result = summary(db_path=args.db)`
- **Гіпотеза root cause**: На рядку 92 обчислюється `average = total / count` без попередньої перевірки `count > 0`; коли база порожня, `count == 0` і Python піднімає `ZeroDivisionError`. Аналогічна потенційна проблема відсутня у циклі по категоріях (рядок 89), оскільки туди можна потрапити лише якщо категорія вже має щонайменше один елемент, але на глобальному рівні захисту немає.
- **Дотичні файли**: `src/storage.py:9-21` (`load_expenses` повертає `[]` для відсутнього або порожнього файлу, що є легітимним станом)

---

## Issue #3 (Security): Path Traversal в `export_to_file`

- **Заявлена локація**: `src/commands.py` — функція `export_to_file`
- **Підтверджена локація**: `src/commands.py:112-114`
- **Функція**: `export_to_file` (рядки 101–119)
- **Сніпет**:
  ```python
  101  def export_to_file(filepath: str, db_path: Path = DEFAULT_DB_PATH) -> Path:
  ...
  111      expenses = load_expenses(db_path)
  112      output = Path(filepath)
  113      output.parent.mkdir(parents=True, exist_ok=True)
  114      with open(output, "w", newline="") as f:
  115          writer = csv.writer(f)
  116          writer.writerow(["id", "description", "amount", "category"])
  117          for e in expenses:
  118              writer.writerow([e["id"], e["description"], e["amount"], e["category"]])
  119      return output
  ```
- **Call-sites**: `src/expense_tracker.py:90` — `result = export_to_file(args.filepath, db_path=args.db)`; значення `args.filepath` береться безпосередньо з CLI без будь-якої перевірки
- **Гіпотеза root cause**: Рядок 112 перетворює рядок `filepath` на `Path`-об'єкт без резолвінгу та перевірки відносно дозволеного каталогу; рядок 113 агресивно створює весь ланцюжок батьківських директорій (`mkdir(parents=True, exist_ok=True)`), що додатково полегшує довільний запис — зловмисник може передати `../../etc/cron.d/pwned` і функція беззаперечно створить директорії та запише туди файл.
- **Дотичні файли**: `src/expense_tracker.py:89-92` (точка введення CLI без валідації шляху)

---

## References

- `src/commands.py:66` — `expenses.pop(expense_id)` — використання ID як індексу масиву (Bug #1)
- `src/commands.py:64` — `if expense_id < 0 or expense_id >= len(expenses)` — помилкова перевірка меж (Bug #1, побічний ефект)
- `src/commands.py:92` — `average = total / count` — відсутній guard для `count == 0` (Bug #2)
- `src/commands.py:112-113` — `output = Path(filepath)` + `mkdir(parents=True)` без валідації шляху (Security Issue #1)
- `src/expense_tracker.py:84` — call-site `delete_expense` (Bug #1)
- `src/expense_tracker.py:72` — call-site `summary` (Bug #2)
- `src/expense_tracker.py:90` — call-site `export_to_file`, `args.filepath` без санітизації (Security Issue #1)
- `src/storage.py:9-21` — `load_expenses` повертає `[]` для порожньої/відсутньої БД (контекст Bug #2)
