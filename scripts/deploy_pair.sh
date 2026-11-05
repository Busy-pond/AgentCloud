#!/usr/bin/env bash
# =============================================================================
# deploy_pair.sh
# AgentCloud Dual-Repository Terminal Deployment Wrapper
#
# Usage:
#   bash scripts/deploy_pair.sh
#   bash scripts/deploy_pair.sh --backend  https://github.com/org/api  \
#                               --frontend https://github.com/org/web  \
#                               --verbose
#
# All flags are forwarded verbatim to scripts/deploy_pair.py
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

PYTHON="${ROOT}/agent/bin/python"

# ── Sanity checks ─────────────────────────────────────────────────────────────
if [[ ! -x "${PYTHON}" ]]; then
  echo ""
  echo "  [ERROR] Python venv not found at: ${PYTHON}"
  echo "          Run this from the AgentCloud project root."
  exit 1
fi

# ── Environment ───────────────────────────────────────────────────────────────
# Source .env if present (non-overriding)
if [[ -f "${ROOT}/.env" ]]; then
  set -o allexport
  # shellcheck disable=SC1090
  source <(grep -E '^[A-Z_]+=.*' "${ROOT}/.env" | grep -v '^#')
  set +o allexport
fi

export LLM_PROVIDER="${LLM_PROVIDER:-gemini}"
export GEMINI_MODEL="${GEMINI_MODEL:-gemini-2.5-flash}"
export PYTHONPATH="${ROOT}/services/repo-scanner:${ROOT}/services/docker-tester/src:${PYTHONPATH:-}"

echo ""
echo "============================================================"
echo "  AgentCloud — Dual Repository Deployment Tool"
echo "  Python  : ${PYTHON}"
echo "  LLM     : ${LLM_PROVIDER} / ${GEMINI_MODEL}"
echo "============================================================"
echo ""

cd "${ROOT}"
exec "${PYTHON}" scripts/deploy_pair.py "$@"

