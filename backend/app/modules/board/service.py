"""Board service."""

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core import events
from app.core.errors import AppError, not_found
from app.modules.board.models import Card, Column
from app.modules.tickets import service as tickets_service

DEFAULT_COLUMNS = ["To Do", "In Progress", "Review", "Done"]


# ---- frozen contract -------------------------------------------------------
def get_ticket_columns(db: Session, ticket_ids: list[int]) -> dict[int, str]:
    """{ticket_id: column name} for the given tickets. Tickets without a card are left out.

    The board column is the ticket's status (To Do, In Progress, ...)."""
    if not ticket_ids:
        return {}
    rows = db.execute(
        select(Card.ticket_id, Column.name)
        .join(Column, Column.id == Card.column_id)
        .where(Card.ticket_id.in_(ticket_ids))
    ).all()
    return {tid: name for tid, name in rows}


def seed_columns(db: Session, project_id: int) -> None:
    if db.scalar(select(func.count()).where(Column.project_id == project_id)):
        return
    for i, name in enumerate(DEFAULT_COLUMNS):
        db.add(Column(project_id=project_id, name=name, position=i))
    db.flush()


def _columns(db: Session, project_id: int) -> list[Column]:
    return list(
        db.scalars(
            select(Column)
            .where(Column.project_id == project_id)
            .order_by(Column.position, Column.id)
        ).all()
    )


def _cards(db: Session, column_id: int) -> list[Card]:
    return list(
        db.scalars(
            select(Card).where(Card.column_id == column_id).order_by(Card.position, Card.id)
        ).all()
    )


def _renumber(cards: list[Card]) -> None:
    for i, c in enumerate(cards):
        c.position = i


def add_card(db: Session, project_id: int, ticket_id: int) -> None:
    """Puts a ticket at the end of the first column (idempotent)."""
    if db.scalar(select(Card).where(Card.ticket_id == ticket_id)):
        return
    seed_columns(db, project_id)
    first = _columns(db, project_id)[0]
    count = db.scalar(select(func.count()).where(Card.column_id == first.id))
    db.add(Card(ticket_id=ticket_id, project_id=project_id, column_id=first.id, position=count))
    db.flush()


def remove_card(db: Session, ticket_id: int) -> None:
    card = db.scalar(select(Card).where(Card.ticket_id == ticket_id))
    if card is None:
        return
    column_id = card.column_id
    db.delete(card)
    db.flush()
    _renumber(_cards(db, column_id))


def get_board(db: Session, project_id: int) -> dict:
    """Returns the board. Heals missing columns/cards (e.g. tickets created before listeners ran)."""
    seed_columns(db, project_id)
    known = set(db.scalars(select(Card.ticket_id).where(Card.project_id == project_id)).all())
    existing = {t["id"] for t in tickets_service.list_project_tickets(db, project_id)}
    for tid in sorted(existing - known):
        add_card(db, project_id, tid)
    for tid in known - existing:  # orphan cards of deleted tickets
        remove_card(db, tid)
    db.commit()
    out = []
    for col in _columns(db, project_id):
        out.append(
            {
                "id": col.id,
                "name": col.name,
                "position": col.position,
                "cards": [
                    {"ticket_id": c.ticket_id, "position": c.position} for c in _cards(db, col.id)
                ],
            }
        )
    return {"columns": out}


def move_card(db: Session, ticket_id: int, actor_id: int, column_id: int, position: int) -> dict:
    card = db.scalar(select(Card).where(Card.ticket_id == ticket_id))
    if card is None:
        raise not_found("Card")
    target = db.get(Column, column_id)
    if target is None or target.project_id != card.project_id:
        raise AppError("invalid_column", "Column does not belong to this project", 422)
    from_column = card.column_id
    source_cards = [c for c in _cards(db, from_column) if c.id != card.id]
    if from_column == column_id:
        dest_cards = source_cards
    else:
        dest_cards = _cards(db, column_id)
    position = max(0, min(position, len(dest_cards)))
    dest_cards.insert(position, card)
    card.column_id = column_id
    _renumber(dest_cards)
    if from_column != column_id:
        _renumber(source_cards)
    db.flush()
    events.emit(
        "ticket.moved",
        {
            "ticket_id": ticket_id,
            "project_id": card.project_id,
            "actor_id": actor_id,
            "from_column": from_column,
            "to_column": column_id,
        },
        db,
    )
    db.commit()
    return {"ticket_id": ticket_id, "column_id": column_id, "position": card.position}


def create_column(db: Session, project_id: int, name: str) -> Column:
    seed_columns(db, project_id)
    count = db.scalar(select(func.count()).where(Column.project_id == project_id))
    col = Column(project_id=project_id, name=name.strip(), position=count)
    db.add(col)
    db.commit()
    return col


def _column(db: Session, project_id: int, column_id: int) -> Column:
    col = db.get(Column, column_id)
    if col is None or col.project_id != project_id:
        raise not_found("Column")
    return col


def rename_column(db: Session, project_id: int, column_id: int, name: str) -> Column:
    col = _column(db, project_id, column_id)
    col.name = name.strip()
    db.commit()
    return col


def delete_column(db: Session, project_id: int, column_id: int) -> None:
    col = _column(db, project_id, column_id)
    if db.scalar(select(func.count()).where(Card.column_id == column_id)):
        raise AppError("column_not_empty", "Move or delete the cards in this column first", 409)
    db.delete(col)
    db.flush()
    for i, c in enumerate(_columns(db, project_id)):
        c.position = i
    db.commit()


def reorder_columns(db: Session, project_id: int, column_ids: list[int]) -> None:
    cols = _columns(db, project_id)
    if sorted(column_ids) != sorted(c.id for c in cols):
        raise AppError("invalid_order", "column_ids must list every column exactly once", 422)
    by_id = {c.id: c for c in cols}
    for i, cid in enumerate(column_ids):
        by_id[cid].position = i
    db.commit()


def delete_project_board(db: Session, project_id: int) -> None:
    db.execute(delete(Card).where(Card.project_id == project_id))
    db.execute(delete(Column).where(Column.project_id == project_id))
