"""Tests for delete_expense — covers Fix #2 (off-by-one / index vs ID)."""

from pathlib import Path

from commands import add_expense, delete_expense, list_expenses

# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


def test_delete_expense_returns_true_when_id_exists(tmp_path: Path) -> None:
    """delete_expense returns True when the given ID exists in the DB."""
    db = tmp_path / "expenses.json"
    expense = add_expense("Coffee", 3.50, db_path=db)
    result = delete_expense(expense["id"], db_path=db)
    assert result is True


def test_delete_expense_removes_item_from_db(tmp_path: Path) -> None:
    """After deletion the DB no longer contains the deleted expense."""
    db = tmp_path / "expenses.json"
    expense = add_expense("Coffee", 3.50, db_path=db)
    delete_expense(expense["id"], db_path=db)
    remaining = list_expenses(db_path=db)
    assert len(remaining) == 0


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


def test_delete_expense_returns_false_on_empty_db(tmp_path: Path) -> None:
    """delete_expense returns False when the DB is empty (no match possible)."""
    db = tmp_path / "expenses.json"
    result = delete_expense(1, db_path=db)
    assert result is False


def test_delete_expense_returns_false_for_nonexistent_id(tmp_path: Path) -> None:
    """delete_expense returns False when the ID does not exist."""
    db = tmp_path / "expenses.json"
    add_expense("Coffee", 3.50, db_path=db)  # id=1
    result = delete_expense(999, db_path=db)
    assert result is False


def test_delete_expense_leaves_other_expenses_intact(tmp_path: Path) -> None:
    """Deleting one expense does not remove any other expense."""
    db = tmp_path / "expenses.json"
    e1 = add_expense("Coffee", 3.50, db_path=db)
    e2 = add_expense("Lunch", 12.00, db_path=db)
    e3 = add_expense("Snack", 2.00, db_path=db)

    delete_expense(e2["id"], db_path=db)

    remaining_ids = {e["id"] for e in list_expenses(db_path=db)}
    assert e1["id"] in remaining_ids
    assert e3["id"] in remaining_ids
    assert e2["id"] not in remaining_ids


# ---------------------------------------------------------------------------
# Regression test — Bug #1: off-by-one (index vs ID)
#
# Baseline behaviour (before fix):
#   delete_expense used `expenses.pop(expense_id)` treating the ID as a
#   zero-based list index.  With 3 expenses [id=1, id=2, id=3], calling
#   delete_expense(2) would pop index 2 (the THIRD item, Snack) instead of the
#   item whose id==2 (Lunch).  The test below would FAIL on the baseline because
#   the remaining IDs would be {1, 2} instead of {1, 3}.
# ---------------------------------------------------------------------------


def test_delete_expense_by_id_not_by_index_regression(tmp_path: Path) -> None:
    """Regression: delete_expense(2) removes the item with id=2, not index 2.

    On the baseline (pop-by-index) code:
        - add Coffee → id=1 (index 0)
        - add Lunch  → id=2 (index 1)
        - add Snack  → id=3 (index 2)
        delete_expense(2) called expenses.pop(2) → removed Snack (index 2)
        → remaining: [{id:1,Coffee}, {id:2,Lunch}]  ← WRONG

    After fix (loop-by-id):
        delete_expense(2) finds e["id"]==2 at index 1, pops it → removed Lunch
        → remaining: [{id:1,Coffee}, {id:3,Snack}]  ← CORRECT
    """
    db = tmp_path / "expenses.json"
    e1 = add_expense("Coffee", 1.0, db_path=db)  # id=1
    e2 = add_expense("Lunch", 2.0, db_path=db)   # id=2
    e3 = add_expense("Snack", 3.0, db_path=db)   # id=3

    result = delete_expense(e2["id"], db_path=db)
    assert result is True

    remaining = list_expenses(db_path=db)
    remaining_ids = [e["id"] for e in remaining]

    # The deleted item must be gone
    assert e2["id"] not in remaining_ids, (
        f"id={e2['id']} (Lunch) should have been deleted but is still present. "
        f"Remaining ids: {remaining_ids}"
    )
    # The other two items must survive
    assert e1["id"] in remaining_ids, f"id={e1['id']} (Coffee) should remain. Got: {remaining_ids}"
    assert e3["id"] in remaining_ids, f"id={e3['id']} (Snack) should remain. Got: {remaining_ids}"


def test_delete_expense_nonexistent_id_after_previous_deletes(tmp_path: Path) -> None:
    """delete_expense returns False for an ID that was already deleted."""
    db = tmp_path / "expenses.json"
    expense = add_expense("Coffee", 3.50, db_path=db)
    delete_expense(expense["id"], db_path=db)
    result = delete_expense(expense["id"], db_path=db)
    assert result is False
