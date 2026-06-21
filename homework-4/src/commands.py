"""Business logic for expense operations."""

import csv
from pathlib import Path

from storage import DEFAULT_DB_PATH, load_expenses, next_id, save_expenses


def add_expense(
    description: str,
    amount: float,
    category: str = "general",
    db_path: Path = DEFAULT_DB_PATH,
) -> dict:
    """Add a new expense to the database.

    Args:
        description: Description of the expense.
        amount: Amount spent.
        category: Expense category.
        db_path: Path to the JSON database file.

    Returns:
        The created expense dictionary with id.
    """
    expenses = load_expenses(db_path)
    expense_id = next_id(expenses)
    expense = {
        "id": expense_id,
        "description": description,
        "amount": amount,
        "category": category,
    }
    expenses.append(expense)
    save_expenses(expenses, db_path)
    return expense


def list_expenses(db_path: Path = DEFAULT_DB_PATH) -> list[dict]:
    """Retrieve all expenses from the database.

    Args:
        db_path: Path to the JSON database file.

    Returns:
        List of all expense dictionaries.
    """
    return load_expenses(db_path)


def delete_expense(expense_id: int, db_path: Path = DEFAULT_DB_PATH) -> bool:
    """Delete an expense by ID.

    Args:
        expense_id: ID of the expense to delete.
        db_path: Path to the JSON database file.

    Returns:
        True if deletion was successful, False otherwise.
    """
    expenses = load_expenses(db_path)
    for i, e in enumerate(expenses):
        if e["id"] == expense_id:
            expenses.pop(i)
            save_expenses(expenses, db_path)
            return True
    return False


def summary(db_path: Path = DEFAULT_DB_PATH) -> dict:
    """Calculate expense summary grouped by category.

    Args:
        db_path: Path to the JSON database file.

    Returns:
        Dictionary with per-category stats (total, average, count).
    """
    expenses = load_expenses(db_path)
    categories: dict[str, dict] = {}
    for e in expenses:
        cat = e["category"]
        if cat not in categories:
            categories[cat] = {"total": 0.0, "count": 0}
        categories[cat]["total"] += e["amount"]
        categories[cat]["count"] += 1
    for _cat, stats in categories.items():
        stats["average"] = stats["total"] / stats["count"] if stats["count"] > 0 else 0.0
    total = sum(e["amount"] for e in expenses)
    count = len(expenses)
    average = total / count if count > 0 else 0.0
    return {
        "categories": categories,
        "total": total,
        "average": average,
        "count": count,
    }


def export_to_file(filepath: str, db_path: Path = DEFAULT_DB_PATH) -> Path:
    """Export all expenses to a CSV file.

    Args:
        filepath: Output file path.
        db_path: Path to the JSON database file.

    Returns:
        Path to the created CSV file.
    """
    expenses = load_expenses(db_path)
    allowed_root = Path.cwd().resolve()
    output = Path(filepath).resolve()
    if not output.is_relative_to(allowed_root):
        msg = f"Export path '{filepath}' is outside the allowed directory '{allowed_root}'"
        raise ValueError(msg)
    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "description", "amount", "category"])
        for e in expenses:
            writer.writerow([e["id"], e["description"], e["amount"], e["category"]])
    return output
