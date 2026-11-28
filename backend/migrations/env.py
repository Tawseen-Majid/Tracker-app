"""Alembic environment. Reads DATABASE_URL through app.core.config (same .env as the API)."""

import importlib
import pkgutil

from alembic import context
from sqlalchemy import engine_from_config, pool

from app import modules
from app.core.config import settings
from app.core.db import Base

# Register every module's tables on Base.metadata (same discovery as app/main.py).
for _m in sorted(m.name for m in pkgutil.iter_modules(modules.__path__) if m.ispkg):
    importlib.import_module(f"app.modules.{_m}.models")

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
