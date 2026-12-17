#!/usr/bin/env bash
# Usage: run_suite.sh <SYSTEM_ID> <BASE_URL>
# Runs the private suite against BASE_URL and prints sanitized results only.
# The full pytest output and JUnit report stay in reports/ and are never printed.
set -euo pipefail

ID="${1:?usage: run_suite.sh <SYSTEM_ID> <BASE_URL>}"
URL="${2:?usage: run_suite.sh <SYSTEM_ID> <BASE_URL>}"
HERE="$(cd "$(dirname "$0")" && pwd)"
SUITE="$HERE/$ID/suite"
[[ "$ID" =~ ^MS[0-9]{3}$ && -d "$SUITE" ]] || { echo "unknown system: $ID" >&2; exit 2; }

PY="$HERE/.venv/bin/python"
SECRET="$HERE/.runner-secret"
[[ -s "$SECRET" ]] || (umask 077; head -c 32 /dev/urandom | xxd -p -c 64 > "$SECRET")

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$HERE/reports/$ID-$STAMP"
mkdir -p "$HERE/reports"

set +e
(cd "$SUITE" && BASE_URL="$URL" "$PY" -m pytest -o junit_family=xunit1 --junitxml="$OUT.xml" \
    -p no:cacheprovider -q > "$OUT.log" 2>&1)
CODE=$?
set -e

echo "run $ID-$STAMP"
if [[ $CODE -eq 2 && ! -s "$OUT.xml" ]] || grep -q "system not ready" "$OUT.log"; then
    echo "system not ready: the application did not answer the readiness checks in time"
    exit 3
fi
[[ -s "$OUT.xml" ]] || { echo "runner error (code $CODE)"; exit 4; }
"$PY" -I "$HERE/sanitize.py" "$ID" "$OUT.xml" "$SECRET"
