"""Smoke tests for expense commands."""

from pathlib import Path

from commands import add_expense


def test_add_expense_returns_dict_with_required_keys(tmp_path: Path) -> None:
    """Test that add_expense returns a dict with id, description, amount, category."""
    db = tmp_path / "test.json"
    result = add_expense("Lunch", 12.50, "food", db_path=db)
    assert isinstance(result, dict)
    assert result["id"] == 1
    assert result["description"] == "Lunch"
    assert result["amount"] == 12.50
    assert result["category"] == "food"
