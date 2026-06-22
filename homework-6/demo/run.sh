#!/usr/bin/env bash
# Demo: run the multi-agent banking pipeline end-to-end.
set -euo pipefail

cd "$(dirname "$0")/.."

if [ -d .venv ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
else
  echo "No .venv found. Create it first:"
  echo "  python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

echo "==> Clearing shared/ runtime files"
find shared -name '*.json' -delete 2>/dev/null || true

echo "==> Running pipeline"
python integrator.py

echo
echo "==> Results in shared/results/"
ls -1 shared/results/
