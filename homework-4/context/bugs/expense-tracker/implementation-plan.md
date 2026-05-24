# Implementation Plan — expense-tracker

## Summary
- Total fixes: 3
- Estimated risk: **Low** (all changes are confined to single functions; no signature changes; no new dependencies)
- Test command (global): `pytest tests/ -v`

---

## Fix #1: ZeroDivisionError in `summary` (Bug #2)

> Applied first because it is self-contained and has zero impact on other fixes.

- **File**: `src/commands.py`
- **Location**: lines 88–92, function `summary`
- **Root cause**: `average = total / count` on line 92 executes unconditionally; when the database is empty `count == 0`, raising `ZeroDivisionError`. The per-category loop on lines 88-89 has the same issue but never triggers in practice (empty `categories` dict means zero iterations) — guard added for correctness.
- **Strategy**: add explicit `count > 0` guard before the global average; set `average = 0.0` when count is zero. For the per-category loop, add the same guard inside the loop body (`stats["count"] > 0`).

### Before
```python
    for _cat, stats in categories.items():
        stats["average"] = stats["total"] / stats["count"]
    total = sum(e["amount"] for e in expenses)
    count = len(expenses)
    average = total / count
```

### After
```python
    for _cat, stats in categories.items():
        stats["average"] = stats["total"] / stats["count"] if stats["count"] > 0 else 0.0
    total = sum(e["amount"] for e in expenses)
    count = len(expenses)
    average = total / count if count > 0 else 0.0
```

### Risk / Side effects
- None. Return shape of `summary()` is unchanged; callers in `expense_tracker.py:72` read `result["average"]` which is still a `float`.

### Test command
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4 && \
  python -m pytest tests/ -v -k "summary" 2>&1 || true
# Reproduce directly:
cd src && python -c "
import tempfile, pathlib
from commands import summary
db = pathlib.Path(tempfile.mktemp(suffix='.json'))
r = summary(db_path=db)
assert r['average'] == 0.0 and r['count'] == 0, f'Expected zero-safe result, got {r}'
print('PASS: ZeroDivisionError fixed')
"
```

### Manual verification
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src
# 1. Empty DB must not crash
python expense_tracker.py --db /tmp/empty-test.json summary
# Expected output: "Total: $0.00 / Average: $0.00 / Count: 0"  (no traceback)

# 2. Non-empty DB still works
python expense_tracker.py --db /tmp/fix1-test.json add "Coffee" 3.50
python expense_tracker.py --db /tmp/fix1-test.json summary
# Expected: Total: $3.50, Average: $3.50, Count: 1
```

---

## Fix #2: Off-by-one in `delete_expense` (Bug #1)

> Applied second because it only touches `delete_expense`; no dependency on Fix #1 or Fix #3.

- **File**: `src/commands.py`
- **Location**: lines 61–68, function `delete_expense`
- **Root cause**: `expenses.pop(expense_id)` treats the user-supplied `expense_id` as a **list index** instead of an **expense identifier**. `next_id()` in `storage.py:36-47` generates IDs as `max(id)+1` (starting at 1), so IDs and list indices are never equivalent. The boundary check `expense_id < 0 or expense_id >= len(expenses)` compounds the error by rejecting valid IDs and accepting invalid ones.
- **Strategy**: replace the index-based lookup with a linear search over `expenses` using `e["id"] == expense_id`. Remove the index-based boundary check entirely. If no matching expense is found, return `False`. Delete via `expenses.pop(i)` where `i` is the found index.

### Before
```python
    expenses = load_expenses(db_path)
    if not expenses:
        return False
    if expense_id < 0 or expense_id >= len(expenses):
        return False
    expenses.pop(expense_id)
    save_expenses(expenses, db_path)
    return True
```

### After
```python
    expenses = load_expenses(db_path)
    for i, e in enumerate(expenses):
        if e["id"] == expense_id:
            expenses.pop(i)
            save_expenses(expenses, db_path)
            return True
    return False
```

### Risk / Side effects
- The `if not expenses: return False` early-exit is subsumed by the loop (empty list → loop body never runs → returns `False`), so behaviour is identical.
- Call-site `expense_tracker.py:84` uses the boolean return unchanged — no modification required there.
- Expenses with non-contiguous IDs (after previous deletions) now delete correctly.

### Test command
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4 && \
  python -m pytest tests/ -v -k "delete" 2>&1 || true
# Reproduce directly:
cd src && python -c "
import tempfile, pathlib
from commands import add_expense, delete_expense, list_expenses

db = pathlib.Path(tempfile.mktemp(suffix='.json'))
e1 = add_expense('Coffee', 3.5, db_path=db)    # id=1
e2 = add_expense('Lunch',  12.0, db_path=db)   # id=2
e3 = add_expense('Snack',  2.0, db_path=db)    # id=3

# Delete middle item — with the bug this deleted index 2 (Snack), not id=2 (Lunch)
result = delete_expense(e2['id'], db_path=db)
assert result is True, 'Expected True'
remaining = list_expenses(db_path=db)
ids = [e['id'] for e in remaining]
assert e2['id'] not in ids, f'id={e2[\"id\"]} should be gone, remaining ids: {ids}'
assert e1['id'] in ids and e3['id'] in ids, f'ids 1 and 3 should remain, got: {ids}'
print('PASS: off-by-one fixed')

# Delete non-existent ID must return False
assert delete_expense(999, db_path=db) is False, 'Expected False for non-existent ID'
print('PASS: non-existent ID returns False')
"
```

### Manual verification
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src
python expense_tracker.py --db /tmp/fix2-test.json add "Coffee" 3.50
python expense_tracker.py --db /tmp/fix2-test.json add "Lunch"  12.00
python expense_tracker.py --db /tmp/fix2-test.json add "Snack"   2.00
python expense_tracker.py --db /tmp/fix2-test.json list
# Expected: #1 Coffee, #2 Lunch, #3 Snack

python expense_tracker.py --db /tmp/fix2-test.json delete 2
python expense_tracker.py --db /tmp/fix2-test.json list
# Expected: #1 Coffee, #3 Snack  (Lunch deleted, not Snack)

python expense_tracker.py --db /tmp/fix2-test.json delete 999
# Expected: "Expense #999 not found." and exit code 1
```

---

## Fix #3: Path Traversal in `export_to_file` (Security #1)

> Applied last because it is the only fix that touches the function signature's behaviour (raising `ValueError`), and the call-site in `expense_tracker.py:90` must handle the new exception.

- **File**: `src/commands.py` (function `export_to_file`) **and** `src/expense_tracker.py` (call-site, lines 89–92)
- **Location**:
  - `commands.py` lines 101–119, function `export_to_file`
  - `expense_tracker.py` lines 89–92, `elif args.command == "export":` block
- **Root cause**: `Path(filepath)` on line 112 is used without resolving symlinks or checking parent directories. An attacker can supply a path like `../../etc/cron.d/evil` and `mkdir(parents=True, exist_ok=True)` on line 113 will silently create the directory tree outside any expected root before writing the file.
- **Strategy**: resolve the input path via `Path(filepath).resolve()` and verify it is within the current working directory (`Path.cwd().resolve()`). If not, raise `ValueError`. The call-site in `expense_tracker.py` catches `ValueError`, prints the error message, and calls `sys.exit(1)`.

### Before (`commands.py`, lines 111–119)
```python
    expenses = load_expenses(db_path)
    output = Path(filepath)
    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "description", "amount", "category"])
        for e in expenses:
            writer.writerow([e["id"], e["description"], e["amount"], e["category"]])
    return output
```

### After (`commands.py`, lines 111–119)
```python
    expenses = load_expenses(db_path)
    allowed_root = Path.cwd().resolve()
    output = Path(filepath).resolve()
    if not str(output).startswith(str(allowed_root)):
        raise ValueError(f"Export path '{filepath}' is outside the allowed directory '{allowed_root}'")
    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "description", "amount", "category"])
        for e in expenses:
            writer.writerow([e["id"], e["description"], e["amount"], e["category"]])
    return output
```

### Before (`expense_tracker.py`, lines 89–92)
```python
    elif args.command == "export":
        result = export_to_file(args.filepath, db_path=args.db)
        expenses = list_expenses(db_path=args.db)
        print(f"Exported {len(expenses)} expenses to {result}")
```

### After (`expense_tracker.py`, lines 89–92)
```python
    elif args.command == "export":
        try:
            result = export_to_file(args.filepath, db_path=args.db)
            expenses = list_expenses(db_path=args.db)
            print(f"Exported {len(expenses)} expenses to {result}")
        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)
```

### Risk / Side effects
- `export_to_file` now raises `ValueError` on traversal attempts instead of silently writing files. Any existing call-site that does not handle `ValueError` will surface an unhandled exception — but the only call-site is `expense_tracker.py:90` which is updated in this same fix.
- Legitimate relative paths like `exports/report.csv` still work because `Path("exports/report.csv").resolve()` resolves against `cwd()` and passes the prefix check.
- `return output` now returns the fully resolved absolute `Path` instead of a relative one. The print in `expense_tracker.py` will show the absolute path — this is acceptable and more informative.

### Test command
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4 && \
  python -m pytest tests/ -v -k "export" 2>&1 || true
# Reproduce directly:
cd src && python -c "
import tempfile, pathlib
from commands import export_to_file, add_expense

db = pathlib.Path(tempfile.mktemp(suffix='.json'))
add_expense('Coffee', 3.5, db_path=db)

# 1. Traversal attempt must raise ValueError
try:
    export_to_file('../../etc/cron.d/evil', db_path=db)
    print('FAIL: should have raised ValueError')
except ValueError as err:
    print(f'PASS: traversal blocked — {err}')

# 2. Legitimate relative path must succeed
import os, tempfile
os.chdir(tempfile.mkdtemp())
out = export_to_file('out/expenses.csv', db_path=db)
assert out.exists(), 'Expected CSV to be created'
print(f'PASS: legitimate export works — {out}')
"
```

### Manual verification
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src

# Normal export — must succeed
python expense_tracker.py --db /tmp/fix3-test.json add "Coffee" 3.50
python expense_tracker.py --db /tmp/fix3-test.json export ./export_output.csv
# Expected: "Exported 1 expenses to <absolute-path>/export_output.csv"

# Path traversal — must be blocked
python expense_tracker.py --db /tmp/fix3-test.json export ../../tmp/evil.csv
# Expected: "Error: Export path '../../tmp/evil.csv' is outside the allowed directory '<cwd>'"
# and exit code 1 (echo $? → 1)
```

---

## Order of Application
1. **Fix #1** — `summary` ZeroDivisionError guard (self-contained, zero risk)
2. **Fix #2** — `delete_expense` off-by-one (self-contained, zero risk)
3. **Fix #3** — `export_to_file` path traversal + call-site update in `expense_tracker.py` (two files, low risk)

---

## References
- `verified-research.md` Verification: PASS (8/8 Excellent) → all 3 issues mapped to fixes above
- Bug #1 (off-by-one) → Fix #2
- Bug #2 (ZeroDivisionError) → Fix #1
- Security #1 (path traversal) → Fix #3
- `bug-context.md` Issue IDs → Fix #1 (Bug #2), Fix #2 (Bug #1), Fix #3 (Security #1)
