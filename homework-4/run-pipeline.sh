#!/usr/bin/env bash
# 4-Agent Pipeline Runner
#
# Запускає 6 агентів послідовно (4 required + 2 для повного циклу):
#   1. Bug Researcher        (sonnet-4-6)
#   2. Bug Research Verifier (opus-4-7)   ⭐ Task 1
#   3. Bug Planner           (sonnet-4-6)
#   4. Bug Fixer             (haiku-4-5)  ⭐ Task 2
#   5. Security Verifier     (opus-4-7)   ⭐ Task 3
#   6. Unit Test Generator   (sonnet-4-6) ⭐ Task 4
#
# Кожен крок: викликає `claude -p` із інструкціями з відповідного .agent.md,
# завантажує skill (де передбачено), пише артефакт у context/bugs/<BUG_ID>/.
#
# Usage:
#   ./run-pipeline.sh                              # bug-id = expense-tracker
#   BUG_ID=other-bug ./run-pipeline.sh             # custom bug
#   DRY_RUN=1 ./run-pipeline.sh                    # лише друкує план без викликів

set -euo pipefail

cd "$(dirname "$0")"

BUG_ID="${BUG_ID:-expense-tracker}"
CONTEXT_DIR="context/bugs/${BUG_ID}"
DRY_RUN="${DRY_RUN:-0}"

mkdir -p "${CONTEXT_DIR}/research"

# -- helpers -----------------------------------------------------------------

run_agent() {
    local stage="$1"
    local title="$2"
    local agent_file="$3"
    local model="$4"
    local prompt="$5"

    echo ""
    echo "[${stage}/6] ${title} (${model})"
    echo "  agent: ${agent_file}"

    if [[ "${DRY_RUN}" == "1" ]]; then
        echo "  [DRY_RUN] would call: claude --model ${model} --agent ${agent_file}"
        return
    fi

    # Invoke Claude Code CLI with the agent's system prompt.
    # The agent .agent.md file contains the full role/process/output spec;
    # the prompt below points to inputs/outputs for this specific run.
    claude --model "${model}" \
           --agent "${agent_file}" \
           --print "${prompt}"
}

echo "🤖 4-Agent Pipeline — bug: ${BUG_ID}"
echo "================================================"

# -- Step 1: Bug Researcher --------------------------------------------------
run_agent 1 "🔍 Bug Researcher" "agents/bug-researcher.agent.md" "claude-sonnet-4-6" "
Follow your agent spec exactly. Inputs:
- ${CONTEXT_DIR}/bug-context.md
- src/
Output: ${CONTEXT_DIR}/research/codebase-research.md
Locate each declared issue with file:line, exact snippet, root cause hypothesis.
"

# -- Step 2: Research Verifier -----------------------------------------------
run_agent 2 "✅ Research Verifier" "agents/research-verifier.agent.md" "claude-opus-4-7" "
Follow your agent spec exactly. Load skill: skills/research-quality-measurement.md.
Inputs:
- ${CONTEXT_DIR}/research/codebase-research.md
- ${CONTEXT_DIR}/bug-context.md
- src/
Output: ${CONTEXT_DIR}/research/verified-research.md
Score A/B/C/D per skill, write required sections.
"

# -- Step 3: Bug Planner -----------------------------------------------------
run_agent 3 "📋 Bug Planner" "agents/bug-planner.agent.md" "claude-sonnet-4-6" "
Follow your agent spec exactly. Inputs:
- ${CONTEXT_DIR}/research/verified-research.md
- src/
Output: ${CONTEXT_DIR}/implementation-plan.md
For each verified bug: Before/After snippets, test command, manual verification.
"

# -- Step 4: Bug Fixer -------------------------------------------------------
run_agent 4 "🔧 Bug Fixer" "agents/bug-fixer.agent.md" "claude-haiku-4-5" "
Follow your agent spec exactly. Inputs:
- ${CONTEXT_DIR}/implementation-plan.md
Apply each fix in Order of Application. Run pytest after each. Stop on BLOCKED/FAILED.
Output: ${CONTEXT_DIR}/fix-summary.md (and modified src/).
"

# -- Step 5: Security Verifier -----------------------------------------------
run_agent 5 "🛡️  Security Verifier" "agents/security-verifier.agent.md" "claude-opus-4-7" "
Follow your agent spec exactly. Inputs:
- ${CONTEXT_DIR}/fix-summary.md
- src/ (changed files)
Walk the 10-category checklist. Rate findings CRITICAL/HIGH/MEDIUM/LOW/INFO.
Output: ${CONTEXT_DIR}/security-report.md (report only, no code edits).
"

# -- Step 6: Unit Test Generator ---------------------------------------------
run_agent 6 "🧪 Unit Test Generator" "agents/unit-test-generator.agent.md" "claude-sonnet-4-6" "
Follow your agent spec exactly. Load skill: skills/unit-tests-FIRST.md.
Inputs:
- ${CONTEXT_DIR}/fix-summary.md
- src/ (changed files)
Generate FIRST-compliant tests in tests/. At least one regression test per fixed bug.
Run pytest. Output: ${CONTEXT_DIR}/test-report.md.
"

echo ""
echo "================================================"
echo "✅ Pipeline complete. Artifacts in ${CONTEXT_DIR}/:"
ls -la "${CONTEXT_DIR}/" "${CONTEXT_DIR}/research/" 2>/dev/null | grep -v '^d' || true
echo ""
echo "Next: review artifacts, run 'pytest tests/ -v' to confirm green."
