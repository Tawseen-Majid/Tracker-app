"""Part 3: Tickets: SQLAlchemy models. TODO(Part 3, Member 3).

Define these tables on `app.core.db.Base`. main.py and migrations/env.py import this file, so
the tables register themselves. No cross-module ForeignKeys except where noted below.

Intended schema (reference; this is what the frozen API contract and the other parts expect):

class Ticket:
    __tablename__ = "tickets"
    __table_args__ = (UniqueConstraint("project_id", "number"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)  # no cross-module FK
    number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    type: Mapped[str] = mapped_column(String(10), default="task")
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    labels: Mapped[list] = mapped_column(JSON, default=list)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    reporter_id: Mapped[int] = mapped_column(Integer, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now
    )

After the models exist, generate the migration once all parts are merged (see GETTING_STARTED.md).
"""
