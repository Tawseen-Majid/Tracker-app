#!/usr/bin/env bash
# Stub smoke test: checks that the backend health endpoint answers. Extend it in the CD stage.
# Usage: scripts/smoke_test.sh [base_url]   (default http://localhost:8000)
set -euo pipefail

BASE_URL="${1:-http://localhost:8000}"

echo "Smoke test against ${BASE_URL}"
body="$(curl --fail --silent --show-error --max-time 10 "${BASE_URL}/api/health")"
echo "health: ${body}"
case "${body}" in
  *'"status":"ok"'*) echo "OK" ;;
  *) echo "FAIL: unexpected health response" >&2; exit 1 ;;
esac
# TODO(CD stage): register a user, log in, create a project and a ticket, check the board.
