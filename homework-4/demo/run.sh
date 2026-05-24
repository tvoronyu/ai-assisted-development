#!/usr/bin/env bash
# Швидке демо CLI Expense Tracker.
# Повний 4-агентний конвеєр — у ../run-pipeline.sh

set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
else
    source .venv/bin/activate
fi

echo "=== Expense Tracker CLI demo ==="
python3 src/expense_tracker.py add "Coffee" 3.5 --category food
python3 src/expense_tracker.py add "Bus ticket" 1.2 --category transport
python3 src/expense_tracker.py list
python3 src/expense_tracker.py summary
