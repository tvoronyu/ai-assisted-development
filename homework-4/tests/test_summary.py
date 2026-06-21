"""Tests for summary — covers Fix #1 (ZeroDivisionError on empty DB)."""

from pathlib import Path

import pytest

from commands import add_expense, delete_expense, summary

# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


def test_summary_single_expense_correct_totals(tmp_path: Path) -> None:
    """summary returns correct total, average, and count for a single expense."""
    db = tmp_path / "expenses.json"
    add_expense("Coffee", 3.50, "drinks", db_path=db)
    result = summary(db_path=db)
    assert result["total"] == 3.50
    assert result["average"] == 3.50
    assert result["count"] == 1


def test_summary_multiple_expenses_groups_by_category(tmp_path: Path) -> None:
    """summary groups expenses by category and computes per-category stats."""
    db = tmp_path / "expenses.json"
    add_expense("Coffee", 3.00, "drinks", db_path=db)
    add_expense("Tea", 2.00, "drinks", db_path=db)
    add_expense("Lunch", 10.00, "food", db_path=db)
    result = summary(db_path=db)

    assert result["count"] == 3
    assert result["total"] == pytest.approx(15.00)
    assert result["average"] == pytest.approx(5.00)

    drinks = result["categories"]["drinks"]
    assert drinks["total"] == pytest.approx(5.00)
    assert drinks["count"] == 2
    assert drinks["average"] == pytest.approx(2.50)

    food = result["categories"]["food"]
    assert food["total"] == pytest.approx(10.00)
    assert food["count"] == 1
    assert food["average"] == pytest.approx(10.00)


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


def test_summary_empty_db_returns_zero_safe_result(tmp_path: Path) -> None:
    """summary on a non-existent (empty) DB returns zero-safe values without crashing."""
    db = tmp_path / "expenses.json"
    result = summary(db_path=db)
    assert result["total"] == 0.0
    assert result["average"] == 0.0
    assert result["count"] == 0
    assert result["categories"] == {}


def test_summary_after_all_expenses_deleted(tmp_path: Path) -> None:
    """summary returns zero-safe values after all expenses have been deleted."""
    db = tmp_path / "expenses.json"
    e = add_expense("Coffee", 3.50, db_path=db)
    delete_expense(e["id"], db_path=db)
    result = summary(db_path=db)
    assert result["total"] == 0.0
    assert result["average"] == 0.0
    assert result["count"] == 0


def test_summary_returns_required_keys(tmp_path: Path) -> None:
    """summary always returns a dict with the four required top-level keys."""
    db = tmp_path / "expenses.json"
    result = summary(db_path=db)
    assert "categories" in result
    assert "total" in result
    assert "average" in result
    assert "count" in result


# ---------------------------------------------------------------------------
# Regression test — Bug #2: ZeroDivisionError on empty DB
#
# Baseline behaviour (before fix):
#   summary computed `average = total / count` without guarding against
#   count == 0.  Calling summary on an empty DB raised:
#       ZeroDivisionError: division by zero
#   The test below would FAIL on the baseline with an unhandled exception.
# ---------------------------------------------------------------------------


def test_summary_empty_db_does_not_raise_zero_division_regression(tmp_path: Path) -> None:
    """Regression: summary on an empty DB must not raise ZeroDivisionError.

    On the baseline (no guard) code:
        expenses = []  →  count = 0  →  average = total / count
        → ZeroDivisionError: division by zero

    After fix (conditional division):
        average = total / count if count > 0 else 0.0
        → returns {"total": 0.0, "average": 0.0, "count": 0, "categories": {}}
    """
    db = tmp_path / "expenses.json"
    # This must not raise any exception whatsoever
    try:
        result = summary(db_path=db)
    except ZeroDivisionError as exc:
        pytest.fail(f"summary raised ZeroDivisionError on empty DB: {exc}")

    assert result["average"] == 0.0
    assert result["count"] == 0
