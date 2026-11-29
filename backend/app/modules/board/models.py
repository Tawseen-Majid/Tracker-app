from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Column(Base):
    __tablename__ = "board_columns"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)
    name: Mapped[str] = mapped_column(String(50))
    position: Mapped[int] = mapped_column(Integer, default=0)


class Card(Base):
    __tablename__ = "board_cards"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(Integer, unique=True)
    project_id: Mapped[int] = mapped_column(Integer, index=True)
    column_id: Mapped[int] = mapped_column(ForeignKey("board_columns.id"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
