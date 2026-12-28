#!/usr/bin/env bash
# Run the tests and the traceability check. CI runs this same script.
# Start every check with "run NAME COMMAND". That gives all of them the same look, here,
# in CI and in the test window of Stephen's dashboard. scripts/pretty.py holds the colors.
# Other languages: add a run line that writes JUnit XML into reports/ before traceability.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
mkdir -p reports
rm -f reports/*.xml
status=0

# The dashboard reads this log. It only exists on Stephen's machine.
log=${CLAUDE_CONFIG_DIR:-${HOME:-}/.claude}/logs/tests.log
[[ -d ${log%/*} ]] || log=/dev/null
[[ -z $(find "$log" -size +5M 2>/dev/null) ]] || mv "$log" "$log.1"

# Color for people. Claude and other programs get plain text.
show=(cat)
if [[ -t 1 || ${GITHUB_ACTIONS:-} == true ]]; then show=(python3 scripts/pretty.py); fi

run() {
  local name=$1
  shift
  { printf '\n[%s %s] %s\n' "$(date +%T)" "$(basename "$PWD")" "$name"; PYTHONUNBUFFERED=1 "$@" 2>&1; } \
    | tee -a "$log" | "${show[@]}" || status=1
}

run tests python3 -m pytest -v --junitxml=reports/pytest.xml \
  --cov --cov-report=term --cov-report=xml:reports/coverage.xml
run traceability python3 scripts/traceability.py
exit "$status"
