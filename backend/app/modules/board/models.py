"""Part 4: Board: SQLAlchemy models. TODO(Part 4, Member 4).

Define these tables on `app.core.db.Base`. main.py and migrations/env.py import this file, so
the tables register themselves. No cross-module ForeignKeys except where noted below.

Intended schema (reference; this is what the frozen API contract and the other parts expect):

class Column:
    __tablename__ = "board_columns"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)
    name: Mapped[str] = mapped_column(String(50))
    position: Mapped[int] = mapped_column(Integer, default=0)

class Card:
    __tablename__ = "board_cards"
    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(Integer, unique=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)
    column_id: Mapped[int] = mapped_column(ForeignKey("board_columns.id"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)

After the models exist, generate the migration once all parts are merged (see GETTING_STARTED.md).
"""
