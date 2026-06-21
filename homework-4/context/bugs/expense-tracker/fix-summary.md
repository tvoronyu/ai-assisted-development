# Fix Summary — expense-tracker

## Overall Status
- Plan items: 3
- Applied: 3
- Blocked: 0
- Failed: 0
- Final test run: PASS

## Changes Made

### Fix #1: ZeroDivisionError in `summary` (Bug #2)
- **File**: `src/commands.py`
- **Location**: lines 88–92 → lines 88–92 (same location after edit)
- **Status**: `APPLIED`
- **Before** (zachytano pered edit-om):
  ```python
      for _cat, stats in categories.items():
          stats["average"] = stats["total"] / stats["count"]
      total = sum(e["amount"] for e in expenses)
      count = len(expenses)
      average = total / count
  ```
- **After** (shcho teper u faili):
  ```python
      for _cat, stats in categories.items():
          stats["average"] = stats["total"] / stats["count"] if stats["count"] > 0 else 0.0
      total = sum(e["amount"] for e in expenses)
      count = len(expenses)
      average = total / count if count > 0 else 0.0
  ```
- **Test command**: 
  ```bash
  cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src && python3 -c "
  import tempfile, pathlib
  from commands import summary
  db = pathlib.Path(tempfile.mktemp(suffix='.json'))
  r = summary(db_path=db)
  assert r['average'] == 0.0 and r['count'] == 0, f'Expected zero-safe result, got {r}'
  print('PASS: ZeroDivisionError fixed')
  "
  ```
- **Test result**: `PASS`
  ```
  PASS: ZeroDivisionError fixed
  ```

### Fix #2: Off-by-one in `delete_expense` (Bug #1)
- **File**: `src/commands.py`
- **Location**: lines 61–68 → lines 61–66 (collapsed from 8 lines to 6 lines)
- **Status**: `APPLIED`
- **Before** (zachytano pered edit-om):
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
- **After** (shcho teper u faili):
  ```python
      expenses = load_expenses(db_path)
      for i, e in enumerate(expenses):
          if e["id"] == expense_id:
              expenses.pop(i)
              save_expenses(expenses, db_path)
              return True
      return False
  ```
- **Test command**:
  ```bash
  cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src && python3 -c "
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
- **Test result**: `PASS`
  ```
  PASS: off-by-one fixed
  PASS: non-existent ID returns False
  ```

### Fix #3: Path Traversal in `export_to_file` (Security #1)
- **File(s)**: `src/commands.py` and `src/expense_tracker.py`
- **Location**: 
  - `commands.py` lines 111–119 → lines 111–123 (expanded from 9 lines to 13 lines)
  - `expense_tracker.py` lines 89–92 → lines 89–96 (expanded from 4 lines to 8 lines)
- **Status**: `APPLIED`
- **Before (`commands.py`, lines 111–119)**:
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
- **After (`commands.py`, lines 111–123)**:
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
- **Before (`expense_tracker.py`, lines 89–92)**:
  ```python
      elif args.command == "export":
          result = export_to_file(args.filepath, db_path=args.db)
          expenses = list_expenses(db_path=args.db)
          print(f"Exported {len(expenses)} expenses to {result}")
  ```
- **After (`expense_tracker.py`, lines 89–96)**:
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
- **Test command**:
  ```bash
  cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src && python3 -c "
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
- **Test result**: `PASS`
  ```
  PASS: traversal blocked — Export path '../../etc/cron.d/evil' is outside the allowed directory '/Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src'
  PASS: legitimate export works — /private/var/folders/hv/btdsdh197gz73fjs3y8jpkd80000gn/T/tmp8vwm1lrh/out/expenses.csv
  ```

## Manual Verification

### Fix #1: ZeroDivisionError — Empty DB must not crash
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src
python3 expense_tracker.py --db /tmp/empty-test.json summary
```
**Output**:
```
Total: $0.00
Average: $0.00
Count: 0
```
✅ **PASS**: No ZeroDivisionError, correct zero-safe result.

### Fix #1: ZeroDivisionError — Non-empty DB still works
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src
python3 expense_tracker.py --db /tmp/fix1-test.json add "Coffee" 3.50
python3 expense_tracker.py --db /tmp/fix1-test.json summary
```
**Output**:
```
Added expense #1: Coffee ($3.5, general)
Total: $3.50
Average: $3.50
Count: 1

By category:
  general: $3.50 (1 items, avg: $3.50)
```
✅ **PASS**: Non-empty DB works correctly with averages.

### Fix #2: Off-by-one — Add 3 expenses
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src
python3 expense_tracker.py --db /tmp/fix2-test.json add "Coffee" 3.50
python3 expense_tracker.py --db /tmp/fix2-test.json add "Lunch" 12.00
python3 expense_tracker.py --db /tmp/fix2-test.json add "Snack" 2.00
python3 expense_tracker.py --db /tmp/fix2-test.json list
```
**Output**:
```
Added expense #1: Coffee ($3.5, general)
Added expense #2: Lunch ($12.0, general)
Added expense #3: Snack ($2.0, general)
#1 | $3.5 | general | Coffee
#2 | $12.0 | general | Lunch
#3 | $2.0 | general | Snack
```
✅ **PASS**: All 3 expenses created with IDs 1, 2, 3.

### Fix #2: Off-by-one — Delete ID #2 (should delete Lunch, not Snack)
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src
python3 expense_tracker.py --db /tmp/fix2-test.json delete 2
python3 expense_tracker.py --db /tmp/fix2-test.json list
```
**Output**:
```
Deleted expense #2
#1 | $3.5 | general | Coffee
#3 | $2.0 | general | Snack
```
✅ **PASS**: ID #2 (Lunch) deleted correctly. IDs #1 and #3 remain.

### Fix #2: Off-by-one — Delete non-existent ID #999
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src
python3 expense_tracker.py --db /tmp/fix2-test.json delete 999
echo "Exit code: $?"
```
**Output**:
```
Expense #999 not found.
Exit code: 1
```
✅ **PASS**: Non-existent ID properly rejected with exit code 1.

### Fix #3: Path Traversal — Normal export must succeed
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src
python3 expense_tracker.py --db /tmp/fix3-test.json add "Coffee" 3.50
python3 expense_tracker.py --db /tmp/fix3-test.json export ./export_output.csv
```
**Output**:
```
Added expense #1: Coffee ($3.5, general)
Exported 1 expenses to /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src/export_output.csv
```
✅ **PASS**: Legitimate export to relative path works.

### Fix #3: Path Traversal — Traversal attempt must be blocked
```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src
python3 expense_tracker.py --db /tmp/fix3-test.json export "../../tmp/evil.csv"
echo "Exit code: $?"
```
**Output**:
```
Error: Export path '../../tmp/evil.csv' is outside the allowed directory '/Users/taras/MyProjects/AI-Assisted/homeworks/homework-4/src'
Exit code: 1
```
✅ **PASS**: Path traversal attack blocked with ValueError and exit code 1.

## Final Test Run

```bash
cd /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4 && python3 -m pytest tests/ -v
```
**Output**:
```
============================= test session starts ==============================
platform darwin -- Python 3.13.5, pytest-9.0.2, pluggy-1.6.0 -- /Library/Frameworks/Python.framework/Versions/3.13/bin/python3
cachedir: .pytest_cache
rootdir: /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4
configfile: pyproject.toml
plugins: cov-7.1.0, asyncio-1.3.0, anyio-4.13.0
asyncio: mode=asyncio_default_fixture_loop_scope
collecting ... collected 1 item

tests/test_commands.py::test_add_expense_returns_dict_with_required_keys PASSED [100%]

============================== 1 passed in 0.01s =============================
```

✅ **PASS**: All existing tests pass. (Note: Only 1 test exists in the suite; full unit tests will be generated by the Unit Test Generator agent.)

## References
- `implementation-plan.md` — джерelo planu
- Modified files:
  - `src/commands.py` (lines 61–66, 88–92, 111–123)
  - `src/expense_tracker.py` (lines 89–96)

---

### Round 2: Security follow-up
**Finding #1 — Path traversal bypass via prefix collision** (security-report.md, HIGH severity) has been remediated:
- Changed `str.startswith` check to `Path.is_relative_to(allowed_root)` in `src/commands.py:113`
- This closes the prefix-collision bypass where `/foo` would match `/foobar`
- Test: bypass attempt with sibling path now properly rejected
