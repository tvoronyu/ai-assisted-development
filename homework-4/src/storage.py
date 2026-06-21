"""JSON storage layer for expenses."""

import json
from pathlib import Path

DEFAULT_DB_PATH = Path.home() / ".expense_tracker.json"


def load_expenses(db_path: Path) -> list[dict]:
    """Load expenses from JSON file.

    Args:
        db_path: Path to the JSON database file.

    Returns:
        List of expense dictionaries.
    """
    if db_path.exists():
        with open(db_path) as f:
            return json.load(f)
    return []


def save_expenses(expenses: list[dict], db_path: Path) -> None:
    """Save expenses to JSON file.

    Args:
        expenses: List of expense dictionaries.
        db_path: Path to the JSON database file.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with open(db_path, "w") as f:
        json.dump(expenses, f, indent=2)


def next_id(expenses: list[dict]) -> int:
    """Generate next available expense ID.

    Args:
        expenses: List of existing expense dictionaries.

    Returns:
        Next available ID.
    """
    if not expenses:
        return 1
    return max(e["id"] for e in expenses) + 1
