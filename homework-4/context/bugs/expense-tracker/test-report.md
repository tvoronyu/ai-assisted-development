# Test Report — expense-tracker

## Summary

| Metric | Value |
|--------|-------|
| Tests generated | 22 (+ 1 pre-existing smoke test = 23 total) |
| Passed | 23 |
| Failed | 0 |
| Runtime | 0.05 s |
| Coverage — `src/commands.py` | **100%** |
| Coverage — `src/storage.py` | **100%** |
| Coverage — `src/expense_tracker.py` | 0% (CLI entry-point; excluded from scope — no CLI subprocess tests) |
| Coverage — TOTAL | 54% |
| Regression tests | **4** |

---

## Tests Generated

### `tests/test_delete_expense.py` (7 tests)

| Test | Type | What it checks |
|------|------|----------------|
| `test_delete_expense_returns_true_when_id_exists` | happy | Returns `True` when the ID is found and deleted |
| `test_delete_expense_removes_item_from_db` | happy | Item is absent from DB after deletion |
| `test_delete_expense_returns_false_on_empty_db` | edge | Returns `False` when DB does not exist yet |
| `test_delete_expense_returns_false_for_nonexistent_id` | edge | Returns `False` for an ID not in the DB |
| `test_delete_expense_leaves_other_expenses_intact` | edge | Only the targeted item is deleted; siblings survive |
| `test_delete_expense_by_id_not_by_index_regression` | **regression** | Proves ID-lookup semantics (Bug #1) |
| `test_delete_expense_nonexistent_id_after_previous_deletes` | edge | Double-delete attempt returns `False` |

### `tests/test_summary.py` (6 tests)

| Test | Type | What it checks |
|------|------|----------------|
| `test_summary_single_expense_correct_totals` | happy | total / average / count for a single entry |
| `test_summary_multiple_expenses_groups_by_category` | happy | per-category breakdown with two categories |
| `test_summary_empty_db_returns_zero_safe_result` | edge | Non-existent DB returns zeros without raising |
| `test_summary_after_all_expenses_deleted` | edge | Zero-safe after all items deleted |
| `test_summary_returns_required_keys` | edge | All four top-level keys always present |
| `test_summary_empty_db_does_not_raise_zero_division_regression` | **regression** | Proves no ZeroDivisionError on empty DB (Bug #2) |

### `tests/test_export_to_file.py` (9 tests)

| Test | Type | What it checks |
|------|------|----------------|
| `test_export_creates_csv_file` | happy | CSV file exists after export |
| `test_export_returns_correct_path` | happy | Return value matches the resolved file path |
| `test_export_csv_contains_header_and_data` | happy | Header row + one row per expense |
| `test_export_subdirectory_created_automatically` | happy | Missing intermediate dirs are created |
| `test_export_empty_db_creates_header_only_csv` | edge | Empty DB → header-only CSV, no crash |
| `test_export_rejects_dotdot_traversal` | security | `../../etc/passwd` raises `ValueError` |
| `test_export_rejects_absolute_path_outside_cwd` | security | Absolute path outside cwd raises `ValueError` |
| `test_export_traversal_regression` | **regression** | `../escaped.csv` raises `ValueError` (Fix #3) |
| `test_export_rejects_sibling_directory_prefix_collision_regression` | **regression** | Sibling-directory prefix bypass blocked (Round 2) |

---

## FIRST Compliance

| Principle | Status | Proof |
|-----------|--------|-------|
| **F — Fast** | PASS | Total runtime 0.05 s; all tests use `tmp_path` + in-process calls; zero `time.sleep`, network, or subprocess |
| **I — Independent** | PASS | Every test receives its own `tmp_path`; no module-level shared state; `monkeypatch.chdir` is scoped to the test |
| **R — Repeatable** | PASS | No `datetime.now()`, `random`, or timezone-dependent assertions |
| **S — Self-validating** | PASS | Each test ends with at least one concrete `assert` against an expected value; no `print`-only diagnostics |
| **T — Timely** | PASS | Tests cover exactly the three functions changed by Bug Fixer (`delete_expense`, `summary`, `export_to_file`); existing `test_commands.py` not duplicated |

---

## Regression Tests (provably catch the bugs)

| Test | Bug / Fix ID | Baseline behaviour (before fix) | Post-fix behaviour |
|------|-------------|----------------------------------|--------------------|
| `test_delete_expense_by_id_not_by_index_regression` | Bug #1 — off-by-one | `expenses.pop(expense_id)` treats ID as list index → deletes **Snack** (index 2) instead of **Lunch** (id=2); remaining IDs would be `{1, 2}` — test assertion `e2["id"] not in remaining_ids` **FAILS** | Correct ID-based lookup removes Lunch; remaining `{1, 3}` — **PASS** |
| `test_summary_empty_db_does_not_raise_zero_division_regression` | Bug #2 — ZeroDivisionError | `average = total / count` with `count == 0` raises `ZeroDivisionError`; the `pytest.fail(...)` inside the `except` block fires — **FAILS** | `count > 0` guard returns `0.0` — **PASS** |
| `test_export_traversal_regression` | Fix #3 — path traversal | No validation at all; `open(filepath, "w")` writes to any path; no `ValueError` raised → `pytest.raises` block fails — **FAILS** | `is_relative_to` guard raises `ValueError` — **PASS** |
| `test_export_rejects_sibling_directory_prefix_collision_regression` | Round 2 — prefix collision | Initial `str.startswith` check passes for sibling `/base/dir-evil/...` because it textually starts with `/base/dir`; no `ValueError` raised → **FAILS** | `Path.is_relative_to()` compares path components correctly; sibling rejected — **PASS** |

---

## Pytest Output

```
============================= test session starts ==============================
platform darwin -- Python 3.13.5, pytest-9.0.2, pluggy-1.6.0 -- /Library/Frameworks/Python.framework/Versions/3.13/bin/python3
cachedir: .pytest_cache
rootdir: /Users/taras/MyProjects/AI-Assisted/homeworks/homework-4
configfile: pyproject.toml
plugins: cov-7.1.0, asyncio-1.3.0, anyio-4.13.0
collected 23 items

tests/test_commands.py::test_add_expense_returns_dict_with_required_keys PASSED [  4%]
tests/test_delete_expense.py::test_delete_expense_returns_true_when_id_exists PASSED [  8%]
tests/test_delete_expense.py::test_delete_expense_removes_item_from_db PASSED [ 13%]
tests/test_delete_expense.py::test_delete_expense_returns_false_on_empty_db PASSED [ 17%]
tests/test_delete_expense.py::test_delete_expense_returns_false_for_nonexistent_id PASSED [ 21%]
tests/test_delete_expense.py::test_delete_expense_leaves_other_expenses_intact PASSED [ 26%]
tests/test_delete_expense.py::test_delete_expense_by_id_not_by_index_regression PASSED [ 30%]
tests/test_delete_expense.py::test_delete_expense_nonexistent_id_after_previous_deletes PASSED [ 34%]
tests/test_export_to_file.py::test_export_creates_csv_file PASSED        [ 39%]
tests/test_export_to_file.py::test_export_returns_correct_path PASSED    [ 43%]
tests/test_export_to_file.py::test_export_csv_contains_header_and_data PASSED [ 47%]
tests/test_export_to_file.py::test_export_subdirectory_created_automatically PASSED [ 52%]
tests/test_export_to_file.py::test_export_empty_db_creates_header_only_csv PASSED [ 56%]
tests/test_export_to_file.py::test_export_rejects_dotdot_traversal PASSED [ 60%]
tests/test_export_to_file.py::test_export_rejects_absolute_path_outside_cwd PASSED [ 65%]
tests/test_export_to_file.py::test_export_traversal_regression PASSED    [ 69%]
tests/test_export_to_file.py::test_export_rejects_sibling_directory_prefix_collision_regression PASSED [ 73%]
tests/test_summary.py::test_summary_single_expense_correct_totals PASSED [ 78%]
tests/test_summary.py::test_summary_multiple_expenses_groups_by_category PASSED [ 82%]
tests/test_summary.py::test_summary_empty_db_returns_zero_safe_result PASSED [ 86%]
tests/test_summary.py::test_summary_after_all_expenses_deleted PASSED    [ 91%]
tests/test_summary.py::test_summary_returns_required_keys PASSED         [ 95%]
tests/test_summary.py::test_summary_empty_db_does_not_raise_zero_division_regression PASSED [100%]

============================== 23 passed in 0.03s ==============================
```

## Coverage

```
Name                     Stmts   Miss  Cover   Missing
------------------------------------------------------
src/commands.py             49      0   100%
src/expense_tracker.py      56     56     0%   4-100
src/storage.py              16      0   100%
------------------------------------------------------
TOTAL                      121     56    54%
=============================== 23 passed in 0.05s ==============================
```

> `expense_tracker.py` is the CLI entry-point (`argparse` + `main()`). It is not covered because unit tests call command functions directly without subprocess invocation. This is expected and out of scope for this unit-test suite.

---

## References

- `context/bugs/expense-tracker/fix-summary.md` — source of changed functions and bug descriptions
- `context/bugs/expense-tracker/bug-context.md` — original baseline behaviour for regression scenarios
- `context/bugs/expense-tracker/security-report.md` — Round 2 prefix-collision finding (Finding #1)
- `skills/unit-tests-FIRST.md` — FIRST discipline rubric applied to every test
- Changed files covered: `src/commands.py` (lines 61–66, 88–92, 111–123)
