"""Part 1: Auth & Users: SQLAlchemy models. TODO(Part 1, Member 1).

Define these tables on `app.core.db.Base`. main.py and migrations/env.py import this file, so
the tables register themselves. No cross-module ForeignKeys except where noted below.

Intended schema (reference; this is what the frozen API contract and the other parts expect):

class User:
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )

After the models exist, generate the migration once all parts are merged (see GETTING_STARTED.md).
"""
