"""Frozen. Auto-imports every app/modules/*/models.py and router.py. Never edit per feature."""

import importlib
import pkgutil
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app import modules
from app.core.config import settings
from app.core.db import Base, SessionLocal, engine
from app.core.errors import AppError, install_error_handlers
from app.core.logging import RequestContextMiddleware, setup_logging

setup_logging(settings.log_level)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.auto_create_tables:
        Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Tracker", version="1.0.0", lifespan=lifespan)
api = app
app.add_middleware(RequestContextMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
install_error_handlers(app)

MODULE_NAMES = sorted(m.name for m in pkgutil.iter_modules(modules.__path__) if m.ispkg)
for name in MODULE_NAMES:
    importlib.import_module(f"app.modules.{name}.models")
for name in MODULE_NAMES:
    router_module = importlib.import_module(f"app.modules.{name}.router")
    app.include_router(router_module.router, prefix="/api/v1")


@app.get("/api/health", tags=["health"])
def health():
    try:
        with SessionLocal() as db:
            db.execute(text("select 1"))
    except Exception as exc:  # pragma: no cover - only when the DB is down
        raise AppError("db_unavailable", "Database is not reachable", 503) from exc
    return {"status": "ok"}
