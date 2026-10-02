#!/usr/bin/env bash
# =============================================================================
# run_all_tests.sh -- AgentCloud Test Runner
# =============================================================================
# Runs every Python test suite across the monorepo in one shot.
#
# Test suites:
#   1. apps/backend/tests/                       (4 files)
#   2. services/repo-scanner/tests/              (2 files)
#   3. services/docker-tester/tests/unit/        (9 files)
#   4. services/docker-tester/tests/integration/ (1 file)
#   5. services/docker-tester/src/sandbox/       (1 file)
#
# Usage:
#   bash scripts/run_all_tests.sh              # run all suites
#   bash scripts/run_all_tests.sh --unit       # skip integration tests
#   bash scripts/run_all_tests.sh --verbose    # pass -v to pytest
#   bash scripts/run_all_tests.sh --failfast   # stop on first failure (-x)
# =============================================================================

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
RESET='\033[0m'

info()    { echo -e "${CYAN}[INFO]${RESET}  $*"; }
success() { echo -e "${GREEN}[PASS]${RESET}  $*"; }
warn()    { echo -e "${YELLOW}[WARN]${RESET}  $*"; }
fail()    { echo -e "${RED}[FAIL]${RESET}  $*"; }
header()  {
  echo -e "\n${BOLD}${CYAN}===================================================${RESET}"
  echo -e "${BOLD}${CYAN}  $*${RESET}"
  echo -e "${BOLD}${CYAN}===================================================${RESET}"
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

SKIP_INTEGRATION=false
PYTEST_EXTRA_ARGS=()

for arg in "$@"; do
  case "$arg" in
    --unit)        SKIP_INTEGRATION=true ;;
    --verbose|-v)  PYTEST_EXTRA_ARGS+=("-v") ;;
    --failfast|-x) PYTEST_EXTRA_ARGS+=("-x") ;;
    --help|-h)
      grep '^#' "$0" | sed 's/^# \?//'
      exit 0
      ;;
    *) PYTEST_EXTRA_ARGS+=("$arg") ;;
  esac
done

VENV_PYTHON=""
for _c in \
  "${ROOT}/agent/Scripts/python.exe" \
  "${ROOT}/agent/Scripts/python" \
  "${ROOT}/agent/bin/python"; do
  if [[ -x "$_c" ]]; then
    VENV_PYTHON="$_c"
    break
  fi
done

resolve_python() {
  local dir="$1"
  for _c in \
    "${dir}/.venv/Scripts/python.exe" \
    "${dir}/.venv/Scripts/python" \
    "${dir}/.venv/bin/python"; do
    [[ -x "$_c" ]] && { echo "$_c"; return; }
  done
  [[ -n "$VENV_PYTHON" ]] && { echo "$VENV_PYTHON"; return; }
  command -v python3 2>/dev/null || command -v python 2>/dev/null || echo ""
}

SUITES_PASSED=0
SUITES_FAILED=0
FAILED_SUITES=()

run_suite() {
  local label="$1"
  local test_path="$2"
  local cwd="${3:-${ROOT}}"

  header "$label"

  local abs_path
  if [[ "${test_path}" == /* ]]; then
    abs_path="${test_path}"
  else
    abs_path="${ROOT}/${test_path}"
  fi

  if [[ ! -e "${abs_path}" ]]; then
    warn "Path not found -- skipping: ${abs_path}"
    return
  fi

  local py
  py="$(resolve_python "${cwd}")"

  if [[ -z "$py" ]]; then
    fail "No Python interpreter found for: $label"
    SUITES_FAILED=$((SUITES_FAILED + 1))
    FAILED_SUITES+=("$label")
    return
  fi

  info "Python : $py"
  info "CWD    : $cwd"
  info "Target : $abs_path"
  echo

  local extra=()
  [[ ${#PYTEST_EXTRA_ARGS[@]} -gt 0 ]] && extra=("${PYTEST_EXTRA_ARGS[@]}")

  if ( cd "${cwd}" && "$py" -m pytest "${abs_path}" --tb=short --no-header "${extra[@]+"${extra[@]}"}" ); then
    success "${label} -- all tests passed"
    SUITES_PASSED=$((SUITES_PASSED + 1))
  else
    fail "${label} -- one or more tests FAILED"
    SUITES_FAILED=$((SUITES_FAILED + 1))
    FAILED_SUITES+=("$label")
  fi
}

run_suite \
  "Backend -- apps/backend/tests" \
  "apps/backend/tests" \
  "${ROOT}/apps/backend"

run_suite \
  "Repo-scanner -- services/repo-scanner/tests" \
  "services/repo-scanner/tests" \
  "${ROOT}/services/repo-scanner"

run_suite \
  "Docker-tester -- unit tests" \
  "services/docker-tester/tests/unit" \
  "${ROOT}/services/docker-tester"

if [[ "$SKIP_INTEGRATION" == "true" ]]; then
  warn "Skipping integration tests (--unit flag set)"
else
  run_suite \
    "Docker-tester -- integration tests" \
    "services/docker-tester/tests/integration" \
    "${ROOT}/services/docker-tester"
fi

run_suite \
  "Docker-tester -- src/sandbox tests" \
  "services/docker-tester/src/sandbox/test_sandbox.py" \
  "${ROOT}/services/docker-tester"

header "TEST SUMMARY"
echo -e "  ${GREEN}Suites passed : ${SUITES_PASSED}${RESET}"

if [[ ${SUITES_FAILED} -gt 0 ]]; then
  echo -e "  ${RED}Suites failed : ${SUITES_FAILED}${RESET}"
  echo
  echo -e "${RED}Failed suites:${RESET}"
  for s in "${FAILED_SUITES[@]}"; do
    echo -e "  ${RED}x${RESET} $s"
  done
  echo
  exit 1
else
  echo -e "  ${GREEN}All suites passed!${RESET}"
  echo
  exit 0
fi