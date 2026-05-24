#!/usr/bin/env python3
"""CLI application for tracking personal expenses."""

import argparse
import sys
from pathlib import Path

from commands import (
    add_expense,
    delete_expense,
    export_to_file,
    list_expenses,
    summary,
)
from storage import DEFAULT_DB_PATH


def main() -> None:
    """Parse CLI arguments and dispatch to command handlers."""
    parser = argparse.ArgumentParser(description="Expense Tracker - Track your personal expenses")
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to the expense database file",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    add_parser = subparsers.add_parser("add", help="Add a new expense")
    add_parser.add_argument("description", help="Description of the expense")
    add_parser.add_argument("amount", type=float, help="Amount spent")
    add_parser.add_argument(
        "--category", default="general", help="Expense category (default: general)"
    )

    subparsers.add_parser("list", help="List all expenses")

    subparsers.add_parser("summary", help="Show expense summary by category")

    delete_parser = subparsers.add_parser("delete", help="Delete an expense")
    delete_parser.add_argument("expense_id", type=int, help="ID of expense to delete")

    export_parser = subparsers.add_parser("export", help="Export expenses to CSV")
    export_parser.add_argument("filepath", help="Output file path")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "add":
        result = add_expense(
            args.description,
            args.amount,
            category=args.category,
            db_path=args.db,
        )
        print(
            f"Added expense #{result['id']}: {result['description']} "
            f"(${result['amount']}, {result['category']})"
        )
    elif args.command == "list":
        expenses = list_expenses(db_path=args.db)
        if not expenses:
            print("No expenses recorded.")
        else:
            for e in expenses:
                print(f"#{e['id']} | ${e['amount']} | {e['category']} | {e['description']}")
    elif args.command == "summary":
        result = summary(db_path=args.db)
        print(f"Total: ${result['total']:.2f}")
        print(f"Average: ${result['average']:.2f}")
        print(f"Count: {result['count']}")
        if result["categories"]:
            print("\nBy category:")
            for cat, stats in result["categories"].items():
                print(
                    f"  {cat}: ${stats['total']:.2f} "
                    f"({stats['count']} items, avg: ${stats['average']:.2f})"
                )
    elif args.command == "delete":
        if delete_expense(args.expense_id, db_path=args.db):
            print(f"Deleted expense #{args.expense_id}")
        else:
            print(f"Expense #{args.expense_id} not found.")
            sys.exit(1)
    elif args.command == "export":
        try:
            result = export_to_file(args.filepath, db_path=args.db)
            expenses = list_expenses(db_path=args.db)
            print(f"Exported {len(expenses)} expenses to {result}")
        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()
