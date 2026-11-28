"""Part 2: Projects & Teams: SQLAlchemy models. TODO(Part 2, Member 2).

Define these tables on `app.core.db.Base`. main.py and migrations/env.py import this file, so
the tables register themselves. No cross-module ForeignKeys except where noted below.

Intended schema (reference; this is what the frozen API contract and the other parts expect):

class Project:
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(5), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[int] = mapped_column(Integer)  # auth user id, no cross-module FK
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )

class ProjectMember:
    __tablename__ = "project_members"
    __table_args__ = (UniqueConstraint("project_id", "user_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    role: Mapped[str] = mapped_column(String(10))  # viewer | member | admin

After the models exist, generate the migration once all parts are merged (see GETTING_STARTED.md).
"""
