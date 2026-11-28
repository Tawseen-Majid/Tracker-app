# Tracker: ticket tracker (DevSecOps group project)

React 18 + Vite + TypeScript frontend, FastAPI + SQLAlchemy 2 backend, PostgreSQL.

**This repository is a skeleton.** The shared scaffold works (config, DB, errors, logging, events, app
shell, UI kit, feature auto-discovery, Alembic setup, API contract), but the five parts are stubs that
each member fills in. Start with **`GETTING_STARTED.md`**, then `OWNERSHIP.md` (who owns which files) and
`contracts/README.md` (the frozen interfaces between parts).

```
backend/app/{main.py, core/, modules/{auth,projects,tickets,board,collab}/}
frontend/src/{app/, shared/, features/{auth,projects,tickets,board,collab}/}
contracts/   openapi.yaml, events.md, README.md
scripts/     check.sh, smoke_test.sh, export_openapi.py, ownership.py
docs/        ARCHITECTURE.md, PIPELINE.md, STORAGE.md
infra/       AWS infrastructure code (stub)
.github/     workflows (stubs), CODEOWNERS, dependabot, PR template
```

## Run locally

Requirements: Python 3.12+, Node 20+. Quick start uses SQLite, so no database is needed yet.

**Linux / macOS / Git Bash**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # set JWT_SECRET; for SQLite set DATABASE_URL=sqlite:///./dev.db
uvicorn app.main:app --reload --port 8000     # http://localhost:8000/docs

# second terminal
cd frontend
npm ci
npm run dev                                    # http://localhost:5173
```

**Windows (cmd)**

```bat
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
rem edit .env: set JWT_SECRET, and DATABASE_URL=sqlite:///./dev.db for a quick start
uvicorn app.main:app --reload --port 8000

rem second terminal
cd frontend
npm ci
npm run dev
```

PostgreSQL (Docker, shared DB, AWS): see `docs/STORAGE.md`. Frontend without a backend:
`npm run dev:mock` (Linux) or `set VITE_MOCK=1 && npm run dev` (cmd) once the parts' `mocks.ts` exist.

Health checks: backend `GET /api/health`, frontend `GET /healthz`. Smoke test: `scripts/smoke_test.sh`.

## Checks (run before every PR)

Linux / Git Bash: `scripts/check.sh`. Windows cmd:

```bat
cd backend && ruff check . && ruff format --check . && pytest --cov
cd ..\frontend && npm run lint && npm run format:check && npm run typecheck && npm test
```

## How the parts fit together

- **Backend modules** are auto-discovered: `modules/<name>/models.py` and `router.py` are imported by `main.py`.
- **Events** (`core/events.py`, payloads in `contracts/events.md`) connect modules.
- **Frontend features** are auto-discovered from `features/*/routes.tsx` and meet through slots.
- **Roles:** viewer < member < admin. Non-members get 404 so existence does not leak.
- Errors look like `{"error": {"code": "...", "message": "..."}}`; all routes are under `/api/v1`.
- `DEV_AUTH=1` lets you act as a user with the header `X-Dev-User: <id>` while Auth is unfinished (tests turn it
  on). Never set it in Docker or AWS.
- Logs are JSON on stdout with a request ID (CloudWatch-ready).

## Changing a contract

Run `cd backend && python ../scripts/export_openapi.py` and open a separate PR for `contracts/`.
