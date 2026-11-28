"""Part 5: Collaboration: SQLAlchemy models. TODO(Part 5, Member 5).

Define these tables on `app.core.db.Base`. main.py and migrations/env.py import this file, so
the tables register themselves. No cross-module ForeignKeys except where noted below.

Intended schema (reference; this is what the frozen API contract and the other parts expect):

class Assignment:
    __tablename__ = "assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(Integer, unique=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)
    assignee_id: Mapped[int] = mapped_column(Integer, index=True)
    assigned_by: Mapped[int] = mapped_column(Integer)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

class Comment:
    __tablename__ = "comments"
    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(Integer, index=True)
    author_id: Mapped[int] = mapped_column(Integer)
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class Activity:
    __tablename__ = "activity"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)
    ticket_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    actor_id: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(50))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

After the models exist, generate the migration once all parts are merged (see GETTING_STARTED.md).
"""
