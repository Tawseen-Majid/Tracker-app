#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://localhost:8080}"
BASE_URL="${BASE_URL%/}"
CHECK_FRONTEND="${CHECK_FRONTEND:-1}"
WAIT_SECONDS="${WAIT_SECONDS:-300}"
API="${BASE_URL}/api/v1"

command -v curl >/dev/null || { echo "curl is required" >&2; exit 2; }
command -v jq >/dev/null || { echo "jq is required" >&2; exit 2; }

fail() { echo "SMOKE TEST FAILED: $*" >&2; exit 1; }
call() { curl --fail-with-body --silent --show-error --max-time 15 "$@"; }

echo "Smoke test against ${BASE_URL}"

# 1. Wait for the backend health endpoint (the load balancer may still be registering targets).
deadline=$((SECONDS + WAIT_SECONDS))
until body="$(call "${BASE_URL}/api/health" 2>/dev/null)" && [ "$(jq -r .status <<<"${body}")" = "ok" ]; do
  [ "${SECONDS}" -lt "${deadline}" ] || fail "health endpoint not ok after ${WAIT_SECONDS}s"
  echo "waiting for ${BASE_URL}/api/health ..."
  sleep 5
done
echo "health: ok"

# 2. Frontend (served by nginx).
if [ "${CHECK_FRONTEND}" = "1" ]; then
  call --output /dev/null "${BASE_URL}/healthz" || fail "frontend /healthz"
  call "${BASE_URL}/" | grep -q 'id="root"' || fail "frontend index.html has no #root"
  echo "frontend: ok"
fi

# 3. Real user flow through the API.
suffix="$(date +%s)${RANDOM}"
email="smoke-${suffix}@example.com"
password="Smoke-${suffix}-pw"
letters=ABCDEFGHIJKLMNOPQRSTUVWXYZ
key=""
for _ in 1 2 3 4; do
  key+="${letters:RANDOM%26:1}"
done

call -X POST "${API}/auth/register" -H 'Content-Type: application/json' \
  -d "{\"email\":\"${email}\",\"name\":\"Smoke Test\",\"password\":\"${password}\"}" >/dev/null \
  || fail "register"
token="$(call -X POST "${API}/auth/login" -H 'Content-Type: application/json' \
  -d "{\"email\":\"${email}\",\"password\":\"${password}\"}" | jq -r .access_token)"
[ -n "${token}" ] && [ "${token}" != "null" ] || fail "login returned no token"
auth="Authorization: Bearer ${token}"
echo "auth: ok"

project_id="$(call -X POST "${API}/projects" -H "${auth}" -H 'Content-Type: application/json' \
  -d "{\"key\":\"${key}\",\"name\":\"Smoke ${suffix}\"}" | jq -r .id)"
[ "${project_id}" != "null" ] || fail "create project"

ticket_id="$(call -X POST "${API}/projects/${project_id}/tickets" -H "${auth}" \
  -H 'Content-Type: application/json' -d '{"title":"Smoke ticket","priority":"high"}' | jq -r .id)"
[ "${ticket_id}" != "null" ] || fail "create ticket"

title="$(call "${API}/tickets/${ticket_id}" -H "${auth}" | jq -r .title)"
[ "${title}" = "Smoke ticket" ] || fail "read ticket back (got '${title}')"

on_board="$(call "${API}/projects/${project_id}/board" -H "${auth}" \
  | jq --argjson id "${ticket_id}" '[.columns[].cards[].ticket_id] | index($id) != null')"
[ "${on_board}" = "true" ] || fail "new ticket is not on the board"
echo "project, ticket and board: ok"

# 4. Clean up what the test created (the user row stays; it is harmless).
call -X DELETE "${API}/projects/${project_id}" -H "${auth}" >/dev/null || fail "delete project"

echo "SMOKE TEST PASSED"