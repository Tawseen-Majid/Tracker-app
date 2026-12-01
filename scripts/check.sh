#!/usr/bin/env bash
# Runs every local check before you open a PR. Linux/macOS/Git Bash. Windows cmd: see README.
set -euo pipefail
cd "$(dirname "$0")/.."

( cd backend && ruff check . && ruff format --check . && pytest --cov )
( cd frontend && npm run lint && npm run format:check && npm run typecheck && npm test )
echo "All checks passed."
