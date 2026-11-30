@echo off
setlocal
rem Starts all three services in separate windows: Postgres (Docker), backend (FastAPI), frontend (Vite).
rem Run from the repo root. Stop each service with Ctrl+C in its window; stop the DB with: docker stop tracker-db
set ROOT=%~dp0

rem ---- 1. Database (Postgres 16 in Docker) ----
where docker >nul 2>nul
if errorlevel 1 (
  echo [db] Docker not found. Set DATABASE_URL=sqlite:///./dev.db in backend\.env to skip Postgres.
) else (
  docker start tracker-db >nul 2>nul
  if errorlevel 1 (
    echo [db] Creating tracker-db container...
    docker run -d --name tracker-db -p 5432:5432 -e POSTGRES_USER=tracker -e POSTGRES_PASSWORD=tracker -e POSTGRES_DB=tracker -v tracker-pgdata:/var/lib/postgresql/data postgres:16
  ) else (
    echo [db] tracker-db started.
  )
  call :waitdb
)

rem ---- 2. Backend (migrate, then API on :8000) ----
if not exist "%ROOT%backend\.env" copy "%ROOT%backend\.env.example" "%ROOT%backend\.env" >nul
if not exist "%ROOT%backend\.venv\Scripts\activate.bat" (
  echo [backend] Creating virtualenv and installing requirements...
  python -m venv "%ROOT%backend\.venv"
  call "%ROOT%backend\.venv\Scripts\activate.bat"
  pip install -r "%ROOT%backend\requirements.txt" -r "%ROOT%backend\requirements-dev.txt"
)
start "Tracker backend :8000" cmd /k "cd /d %ROOT%backend && call .venv\Scripts\activate.bat && alembic upgrade head && uvicorn app.main:app --reload --port 8000"

rem ---- 3. Frontend (Vite on :5173) ----
if not exist "%ROOT%frontend\node_modules" (
  echo [frontend] Installing npm packages...
  pushd "%ROOT%frontend" && call npm ci && popd
)
start "Tracker frontend :5173" cmd /k "cd /d %ROOT%frontend && npm run dev"

echo.
echo Backend:  http://localhost:8000/docs
echo Frontend: http://localhost:5173
endlocal
exit /b 0
goto :eof

:waitdb
echo [db] Waiting for Postgres to accept connections...
:waitloop
docker exec tracker-db pg_isready -U tracker >nul 2>nul
if errorlevel 1 (
  timeout /t 1 /nobreak >nul
  goto waitloop
)
goto :eof
