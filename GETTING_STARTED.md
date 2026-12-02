> **Status note.** This guide is the original onboarding for the five-part scaffold and is kept for reference. All five parts are now implemented, the CI/CD pipeline and the AWS deployment are in place. For running, deploying and operating the project, start with `README.md`, `docs/PIPELINE.md` and `docs/AWS_DEPLOYMENT.md`.

# Getting started (for the five members)

## 1. First commit (one person, once)

Unzip into your cloned empty repo and push the skeleton to `main` in one commit:

```bash
git add -A && git commit -m "chore: repo skeleton" && git push origin main
```

Then in GitHub: protect `main` (pull request required, at least 1 review, no force push), and add the
four others as collaborators. Edit `MEMBERS` in `scripts/ownership.py` with real names and GitHub
handles, run `python scripts/ownership.py`, and push that as its own small PR (it rewrites
`OWNERSHIP.md` and `.github/CODEOWNERS`).

## 2. Each member: your branch, your folders

| Part | Branch | You edit only |
|---|---|---|
| Auth & Users | `feat/auth` | `backend/app/modules/auth/`, `frontend/src/features/auth/` |
| Projects & Teams | `feat/projects` | `backend/app/modules/projects/`, `frontend/src/features/projects/` |
| Tickets | `feat/tickets` | `backend/app/modules/tickets/`, `frontend/src/features/tickets/` |
| Board | `feat/board` | `backend/app/modules/board/`, `frontend/src/features/board/` |
| Collaboration | `feat/collab` | `backend/app/modules/collab/`, `frontend/src/features/collab/` |

```bash
git pull && git switch -c feat/<part>
```

Everything outside your folders is the frozen scaffold. Do not edit it; ask in a PR if it must change.
Because nobody touches the same files, your branches will not conflict.

## 3. How to fill in your stubs

Every stub file starts with a `TODO(Part N, Member N)` note saying what to build.

**Backend** (`backend/app/modules/<part>/`)

1. `models.py`: the docstring lists the intended tables and columns. Write them as SQLAlchemy models.
2. `schemas.py`: Pydantic models; shapes must match `contracts/openapi.yaml`.
3. `service.py`: every function is stubbed with the right name and signature. Implement them. The
   functions marked FROZEN currently return empty values (`None`, `[]`, `{}`); other parts call them,
   so implement and announce those first.
4. `router.py`: add the routes listed in the docstring to the empty `router`. `main.py` picks it up.
5. `listeners.py` (tickets, board, collab): register event handlers with `@on("event.name")`.
6. `tests/test_<part>.py`: replace the placeholder with real tests, using the fixtures in
   `backend/conftest.py` (`client`, `make_project`, `make_ticket`, `as_user`).
7. When your part is done, set `IMPLEMENTED = True` in `modules/<part>/__init__.py`.

**Frontend** (`frontend/src/features/<part>/`)

1. `api.ts`: typed axios wrappers (`http` from `app/http`). The comment lists the original function names.
2. `pages/` and `components/`: replace the `<Stub />` with the real UI. Keep the export names, because
   `routes.tsx` and the slot registrations import them.
3. `routes.tsx`: already wired. Features never import each other; they meet through slots
   (`shared/slots.tsx`): `user-picker`, `ticket-detail-extras`, `board-card-badge`,
   `ticket-assignee-field`, `ticket-assignee-badge`.
4. `mocks.ts`: msw handlers for your endpoints, used by `npm run dev:mock` and by tests.
5. `__tests__/`: replace the placeholder test.

Run the checks from `README.md` before every PR.

## 4. Merge order

1. **Scaffold PRs** (if any) first.
2. **Auth** first, then **Projects** (everyone's permission checks use `projects.service.get_role`),
   then **Tickets**, then **Board** and **Collaboration** in any order.
3. Until Auth lands, develop with `DEV_AUTH=1` and the `X-Dev-User: <id>` header.

Open a PR from `feat/<part>` into `main` as soon as something works; small, frequent PRs are better
than one big one at the end. Keep your own commits (do not squash away who did what).

## 5. After all five parts are merged (last person)

1. Generate the single schema migration and review it:
   ```bash
   cd backend
   alembic revision --autogenerate -m "initial schema" --rev-id 0001
   alembic upgrade head
   ```
   (`docs/reference/0001_initial_schema.py.txt` is the original design's migration, for comparison.)
2. Run the whole suite. `tests/test_contract.py`, `test_integration.py` and `test_migrations.py`
   unlock automatically once all five `IMPLEMENTED` flags are `True`.
3. Restore the full frontend smoke test in `frontend/src/__tests__/smoke.test.tsx`, and raise the
   coverage thresholds again (`backend/pyproject.toml`, `frontend/vite.config.ts`).
4. Set `DEV_AUTH=0`, confirm everything still works with real tokens, then start the Docker stage.

## 6. What is stubbed for later stages

`.github/workflows/` (manual-trigger stubs), `backend/Dockerfile`, `frontend/Dockerfile`,
`docker-compose.yml`, `infra/`, `docs/PIPELINE.md`, `SECURITY.md`, `scripts/smoke_test.sh`.
Each has a `TODO(... stage)` note.
