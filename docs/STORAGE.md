# Storage: how it works, and how to move to one shared database

Everything below was run against a real PostgreSQL 16 (migrate, seed, API calls, project delete), not only SQLite.

## 1. How storage works today

**Library.** SQLAlchemy 2 (declarative models, sync sessions) with the `psycopg` 3 driver. No ORM-level cross-module relations.

**Where the pieces are**

| What | Where |
|---|---|
| Connection string | `DATABASE_URL`, read by `backend/app/core/config.py` (from the environment or `backend/.env`) |
| Engine, `SessionLocal`, `Base`, `get_db` | `backend/app/core/db.py` |
| Tables | each module's `models.py` (auth: `users`; projects: `projects`, `project_members`; tickets: `tickets`; board: `board_columns`, `board_cards`; collab: `assignments`, `comments`, `activity`) |
| Commit points | the module `service.py` functions call `db.commit()`; event listeners never commit, so a change and its side effects (activity row, board card, ...) are one transaction |

**One request = one session.** FastAPI gives each request a session through `get_db`, closed at the end. The app keeps no state on local disk and no state in memory between requests (the event bus is a plain in-process function call inside the request). That is what makes it safe to run several copies later.

**How tables get created.** `main.py` imports every `modules/*/models.py` so all tables are on `Base.metadata`, then at startup runs `Base.metadata.create_all(engine)`. `create_all` only creates *missing* tables. It never adds a column to a table that already exists, never changes types and never drops anything. So after you change a model, a database that already has the table silently keeps the old shape. That is the reason migrations are needed once more than one database exists.

**Migrations (new).** The original scaffold had **no migrations**. This change adds Alembic:

- `backend/alembic.ini`, `backend/migrations/env.py` (reads `DATABASE_URL`, discovers every module's models like `main.py` does)
- `backend/migrations/versions/0001_initial_schema.py`: the full current schema
- `AUTO_CREATE_TABLES` setting (default `1`, same behaviour as before). Set `0` and the app stops creating tables; only `alembic upgrade head` changes the schema.
- `backend/tests/test_migrations.py` fails if a model changes without a matching migration (it builds the schema from the migrations and compares it to the models).

**Local Postgres vs tests.**

| | Tests | Local run |
|---|---|---|
| Database | SQLite in memory (`conftest.py` forces `DATABASE_URL`) | PostgreSQL 16 in Docker |
| Schema | `create_all` before each test, `drop_all` after | `create_all` at startup, or Alembic when `AUTO_CREATE_TABLES=0` |
| Auth | `DEV_AUTH=1`, header `X-Dev-User` | real JWT |

The code uses only portable column types (`JSON`, `Text`, `Date`, `DateTime(timezone=True)`), and ticket label filtering is done in Python, so both engines behave the same. Postgres-only behaviour (sequences, the unique `(project_id, number)` ticket constraint under concurrent creates) is not covered by the SQLite tests; step 7 below adds a Postgres run to CI.

**Rules the data model follows** (see `contracts/README.md`): modules store other modules' ids as plain integers with no foreign keys, so deleting across modules is done with events. The only foreign key is `board_cards.column_id -> board_columns.id`, inside the board module.

**Data lifetime on a laptop.** The README's `docker run ... postgres:16` has no volume. Removing the container (`docker rm`) deletes the data. Use the Compose file or `-v trackerdata:/var/lib/postgresql/data` (below).

## 2. Moving to one shared, central database

Goal: every teammate, CI and later the AWS stages (RDS, several ASG instances) use the same schema, and AWS uses one database that all instances share.

Important distinction: **share the schema through git (migrations); share the data through a hosted database.** Five people editing models against one live dev database will break each other's work, so the recommended setup is:

- each person: their own local Postgres, built only from migrations (identical schema for everybody);
- one shared database for integration/staging, and later RDS: reached only through `DATABASE_URL`.

### Step 1. Choose where the shared database lives

Any PostgreSQL 16 reachable from every client works (a managed free-tier Postgres for the team before AWS, then RDS). Nothing in the code changes, only `DATABASE_URL`. Do not expose a teammate's laptop to the internet.

### Step 2. Create the database and an app user (once, as the admin user)

```sql
CREATE USER tracker_app WITH PASSWORD '<long-random-password>';
CREATE DATABASE tracker OWNER tracker_app;
```

For stricter setups use one user that runs migrations (owner) and a second with only `SELECT/INSERT/UPDATE/DELETE` for the running app.

### Step 3. Point the app at it

`backend/.env` (never commit this file):

```
DATABASE_URL=postgresql+psycopg://tracker_app:<password>@<host>:5432/tracker?sslmode=require
JWT_SECRET=<same long random value for everyone using this database>
AUTO_CREATE_TABLES=0
```

Use `sslmode=require` for anything that is not on your own machine (RDS requires TLS in practice). If the password has special characters, URL-encode them (`@` becomes `%40`).

### Step 4. Create the schema with Alembic

Windows cmd, from the `backend` folder with the venv active (`.venv\Scripts\activate`):

```bat
alembic upgrade head
alembic current
```

If a database was already created by the old `create_all` startup (your current local one), `upgrade` fails with "relation already exists". Tell Alembic the tables are already there instead:

```bat
alembic stamp head
```

### Step 5. Seed (optional)

```bat
python -m app.seed
```

Creates `ann@example.com` / `bob@example.com` (password `password123`), a demo project, tickets, an assignment and a comment. It skips if any user exists. Seed demo data only into dev/staging, never into a real production database. Run `alembic upgrade head` first when `AUTO_CREATE_TABLES=0`.

### Step 6. How the team changes the schema from now on

1. Change a model in your own module's `models.py`.
2. From `backend`: `alembic revision --autogenerate -m "add due reminder"`
3. Read the generated file in `backend/migrations/versions/` (autogenerate cannot see renames or data fixes), then commit it.
4. Everyone else pulls and runs `alembic upgrade head`.

Migration files live in one shared folder, so treat them like the other scaffold files: a small PR of their own, two approvals. If two people create a migration at the same time, Alembic reports two heads. Fix by rebasing one of them (set its `down_revision` to the other's id) or `alembic merge heads -m "merge"`. Check with `alembic heads` (must print one line).

Moving existing local data to the shared database (optional; re-seeding is usually easier). Local Docker container name `trackerdb`:

```bat
docker exec trackerdb pg_dump -U tracker --data-only --inserts tracker > data.sql
psql "postgresql://tracker_app:<password>@<host>:5432/tracker?sslmode=require" -f data.sql
```

Run it only into an empty, freshly migrated database (the dump also resets the id counters). Into a database that already has rows it will collide.

### Step 7. Run the tests against Postgres too (CI stage)

The test suite uses SQLite for speed. In the CI stage add a Postgres service container and a job that runs `alembic upgrade head`, the seed and a smoke call to `/api/health`, so a migration that only breaks on Postgres is caught before merge. `backend/tests/test_migrations.py` already guards model/migration drift.

### Step 8. What changes for AWS (RDS + several ASG instances)

- **RDS PostgreSQL, Multi-AZ, in private subnets across the two AZs.** The RDS security group allows port 5432 only from the application instances' security group. No public access.
- **`DATABASE_URL` and `JWT_SECRET` come from Secrets Manager or SSM Parameter Store** and are injected as environment variables into the container/instance. They are never baked into the image or committed. All instances must use the same `JWT_SECRET`, otherwise a token issued by one instance is rejected by another.
- **Set `AUTO_CREATE_TABLES=0` on every instance.**
- **Run migrations once per deploy, not at instance start.** With several instances starting together, each running `alembic upgrade head` races the others. Make `alembic upgrade head` a one-off pipeline step (a single task or the first CD job) that must succeed before the new version is rolled out to the ASG.
- **Write migrations that old and new code both survive** (add a column as nullable first, remove one in a later release), because during a rolling deploy both versions run against the same database.
- **Connection count.** Each instance keeps its own pool (SQLAlchemy default: 5 connections plus 10 overflow per process, per uvicorn worker). Keep `instances x workers x 15` below the RDS `max_connections`; add RDS Proxy if you scale out a lot. If you need other numbers, `pool_size` and `max_overflow` go in `core/db.py` (a scaffold change).
- **Health check.** `GET /api/health` runs `select 1` against the database, so the load balancer drops an instance that cannot reach RDS. Use it as the target-group health check.
- **Backups.** Enable automated RDS backups (retention of at least 7 days) and note the restore procedure in the monitoring/ops stage.
- **Logs.** The app already logs JSON to stdout; ship them to CloudWatch from the instances.

## 3. Quick reference (Windows cmd)

Start a local Postgres that keeps its data:

```bat
docker run -d --name trackerdb -e POSTGRES_USER=tracker -e POSTGRES_PASSWORD=tracker -e POSTGRES_DB=tracker -p 5432:5432 -v trackerdata:/var/lib/postgresql/data postgres:16
```

(single line in cmd; `^` continues a line if you prefer.)

Backend setup and schema from migrations:

```bat
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
rem edit .env: set JWT_SECRET, and AUTO_CREATE_TABLES=0 to use migrations
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

Frontend: `cd frontend`, `npm ci`, `npm run dev`.

Useful Alembic commands: `alembic current`, `alembic history`, `alembic upgrade head`, `alembic downgrade -1`, `alembic revision --autogenerate -m "message"`, `alembic check`.
