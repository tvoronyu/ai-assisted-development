#!/usr/bin/env bash
# Claude Code PreToolUse hook: when a Bash `git push` is about to run, enforce the
# 80% coverage gate. Exit code 2 blocks the tool call. Other commands pass through.
# Reads the tool-call JSON from stdin.
set -uo pipefail

input="$(cat)"
cmd="$(printf '%s' "$input" \
  | python3 -c "import sys, json; print(json.load(sys.stdin).get('tool_input', {}).get('command', ''))" \
  2>/dev/null || true)"

case "$cmd" in
  *"git push"*)
    HOOK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    PROJECT_DIR="$(dirname "$HOOK_DIR")"
    cd "$PROJECT_DIR" || exit 0
    if [ -d .venv ]; then
      # shellcheck disable=SC1091
      source .venv/bin/activate
    fi
    if ! python -m pytest --cov --cov-fail-under=80 -q >/tmp/coverage-gate.log 2>&1; then
      echo "Coverage gate failed (<80%). Push blocked. See /tmp/coverage-gate.log" >&2
      exit 2
    fi
    ;;
esac

exit 0
