#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:?usage: loadtest.sh BASE_URL [duration_seconds] [concurrency]}"
BASE_URL="${BASE_URL%/}"
DURATION="${2:-600}"
CONCURRENCY="${3:-100}"

command -v ab >/dev/null || { echo "Apache Bench (ab) is required" >&2; exit 2; }

echo "Load test: ${CONCURRENCY} concurrent users for ${DURATION}s against ${BASE_URL}"
echo "Started at $(date -u +%FT%TZ). Watch CPU and Auto Scaling activity in the AWS console."

# -n is set very high so that -t (time limit) ends the run. Mix the SPA and the API.
ab -k -n 100000000 -t "${DURATION}" -c "${CONCURRENCY}" "${BASE_URL}/api/health" &
ab -k -n 100000000 -t "${DURATION}" -c "$((CONCURRENCY / 2))" "${BASE_URL}/" &
wait
echo "Load test finished at $(date -u +%FT%TZ). Scale-in should start after about 15 minutes of low CPU."