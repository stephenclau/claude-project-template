#!/usr/bin/env bash
# Run the tests and the traceability check. CI runs this same script.
# Other languages: write JUnit XML into reports/ before traceability.py runs.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
mkdir -p reports
rm -f reports/*.xml
status=0
# On Stephen's machine, also stream the run to the test window of his dashboard.
log=${CLAUDE_CONFIG_DIR:-${HOME:-}/.claude}/logs/tests.log
[[ -d ${log%/*} ]] || log=/dev/null
[[ -z $(find "$log" -size +5M 2>/dev/null) ]] || mv "$log" "$log.1"
printf '\n[%s %s] tests\n' "$(date +%T)" "$(basename "$PWD")" >>"$log"
PYTHONUNBUFFERED=1 python3 -m pytest -v --junitxml=reports/pytest.xml \
  --cov --cov-report=term --cov-report=xml:reports/coverage.xml 2>&1 | tee -a "$log" || status=1
python3 scripts/traceability.py | tee -a "$log" || status=1
exit "$status"
