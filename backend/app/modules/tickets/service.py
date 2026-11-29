"""Tickets service. get_ticket and list_project_tickets are frozen cross-module contracts."""

from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import events
from app.core.deps import check_role, has_role
from app.core.errors import AppError, forbidden, not_found
from app.modules.tickets.models import Ticket


def _brief(t: Ticket) -> dict:
    return {
        "id": t.id,
        "project_id": t.project_id,
        "number": t.number,
        "title": t.title,
        "priority": t.priority,
        "type": t.type,
        "reporter_id": t.reporter_id,
    }


# ---- frozen contracts -------------------------------------------------------
def get_ticket(db: Session, ticket_id: int) -> dict | None:
    """{id, project_id, number, title, priority, type, reporter_id} or None."""
    t = db.get(Ticket, ticket_id)
    return _brief(t) if t else None


def list_project_tickets(db: Session, project_id: int) -> list[dict]:
    """Same shape as get_ticket, for every ticket in the project, ordered by number."""
    rows = db.scalars(
        select(Ticket).where(Ticket.project_id == project_id).order_by(Ticket.number)
    ).all()
    return [_brief(t) for t in rows]


# ---- module logic ------------------------------------------------------------
def _load_for(db: Session, ticket_id: int, user_id: int, min_role: str) -> tuple[Ticket, str]:
    t = db.get(Ticket, ticket_id)
    if t is None:
        raise not_found("Ticket")
    role = check_role(db, t.project_id, user_id, "viewer")  # 404 for non-members
    if not has_role(role, min_role):
        raise forbidden(f"Requires role {min_role} or higher")
    return t, role


def create_ticket(db: Session, project_id: int, user_id: int, data: dict) -> Ticket:
    for attempt in range(3):
        number = (
            db.scalar(select(func.max(Ticket.number)).where(Ticket.project_id == project_id)) or 0
        ) + 1
        t = Ticket(project_id=project_id, number=number, reporter_id=user_id, **data)
        db.add(t)
        try:
            db.flush()
        except IntegrityError:  # pragma: no cover - two creates raced for the same number
            db.rollback()
            if attempt == 2:
                raise AppError("conflict", "Could not allocate a ticket number", 409) from None
            continue
        events.emit(
            "ticket.created",
            {"ticket_id": t.id, "project_id": project_id, "actor_id": user_id, "title": t.title},
            db,
        )
        db.commit()
        return t
    raise AssertionError("unreachable")  # pragma: no cover


def list_tickets(
    db: Session,
    project_id: int,
    *,
    q: str | None = None,
    type: str | None = None,
    priority: str | None = None,
    label: str | None = None,
    reporter_id: int | None = None,
    ids: list[int] | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    stmt = select(Ticket).where(Ticket.project_id == project_id)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(
            or_(func.lower(Ticket.title).like(like), func.lower(Ticket.description).like(like))
        )
    if type:
        stmt = stmt.where(Ticket.type == type)
    if priority:
        stmt = stmt.where(Ticket.priority == priority)
    if reporter_id is not None:
        stmt = stmt.where(Ticket.reporter_id == reporter_id)
    if ids is not None:
        stmt = stmt.where(Ticket.id.in_(ids))

    rows = db.scalars(stmt.order_by(Ticket.number.desc())).all()
    if label:
        # Labels are a JSON list; filtering in Python keeps this portable (SQLite and Postgres).
        rows = [t for t in rows if label in (t.labels or [])]
    total = len(rows)
    start = (page - 1) * page_size
    return {
        "items": rows[start : start + page_size],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def get_for_user(db: Session, ticket_id: int, user_id: int) -> Ticket:
    return _load_for(db, ticket_id, user_id, "viewer")[0]


def update_ticket(db: Session, ticket_id: int, user_id: int, changes: dict) -> Ticket:
    t, _ = _load_for(db, ticket_id, user_id, "member")
    diff = {}
    for field, new in changes.items():
        old = getattr(t, field)
        if old != new:
            diff[field] = [_jsonable(old), _jsonable(new)]
            setattr(t, field, new)
    if diff:
        db.flush()
        events.emit(
            "ticket.updated",
            {"ticket_id": t.id, "project_id": t.project_id, "actor_id": user_id, "changes": diff},
            db,
        )
    db.commit()
    return t


def delete_ticket(db: Session, ticket_id: int, user_id: int) -> None:
    t, role = _load_for(db, ticket_id, user_id, "viewer")
    if not (role == "admin" or (t.reporter_id == user_id and has_role(role, "member"))):
        raise forbidden("Only the reporter or a project admin can delete this ticket")
    payload = {"ticket_id": t.id, "project_id": t.project_id, "actor_id": user_id, "title": t.title}
    db.delete(t)
    db.flush()
    events.emit("ticket.deleted", payload, db)
    db.commit()


def delete_project_tickets(db: Session, project_id: int) -> None:
    """project.deleted listener: removes every ticket of the project (no per-ticket events)."""
    db.execute(delete(Ticket).where(Ticket.project_id == project_id))


def _jsonable(v):
    return v.isoformat() if hasattr(v, "isoformat") else v
