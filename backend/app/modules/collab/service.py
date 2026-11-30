"""Collaboration service: assignments, comments, activity, stats.

Every call is authorised by looking up the ticket's project via tickets.service.get_ticket
and the caller's role via projects.service.get_role (through core.deps.check_role).
"""

from datetime import UTC, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core import events
from app.core.deps import check_role
from app.core.errors import AppError, forbidden, not_found
from app.modules.board import service as board_service
from app.modules.collab.models import Activity, Assignment, Comment
from app.modules.projects import service as projects_service
from app.modules.tickets import service as tickets_service


def _ticket_and_role(db: Session, ticket_id: int, user_id: int, min_role: str) -> tuple[dict, str]:
    ticket = tickets_service.get_ticket(db, ticket_id)
    if ticket is None:
        raise not_found("Ticket")
    return ticket, check_role(db, ticket["project_id"], user_id, min_role)


# ---- assignee ----------------------------------------------------------------
def set_assignee(db: Session, ticket_id: int, actor_id: int, assignee_id: int | None) -> dict:
    ticket, _ = _ticket_and_role(db, ticket_id, actor_id, "member")
    if ticket["reporter_id"] != actor_id:
        raise forbidden("Only the ticket reporter can change the assignee")
    pid = ticket["project_id"]
    if assignee_id is not None and projects_service.get_role(db, pid, assignee_id) is None:
        raise AppError("invalid_assignee", "Assignee must be a member of the project", 422)
    current = db.scalar(select(Assignment).where(Assignment.ticket_id == ticket_id))
    previous = current.assignee_id if current else None
    if previous != assignee_id:
        if assignee_id is None:
            db.delete(current)
        elif current:
            current.assignee_id, current.assigned_by = assignee_id, actor_id
            current.assigned_at = datetime.now(UTC)
        else:
            db.add(
                Assignment(
                    ticket_id=ticket_id,
                    project_id=pid,
                    assignee_id=assignee_id,
                    assigned_by=actor_id,
                )
            )
        db.flush()
        events.emit(
            "ticket.assigned",
            {
                "ticket_id": ticket_id,
                "project_id": pid,
                "actor_id": actor_id,
                "assignee_id": assignee_id,
                "previous_assignee_id": previous,
            },
            db,
        )
    db.commit()
    return {"ticket_id": ticket_id, "assignee_id": assignee_id}


def get_assignee(db: Session, ticket_id: int, user_id: int) -> dict:
    _ticket_and_role(db, ticket_id, user_id, "viewer")
    a = db.scalar(select(Assignment).where(Assignment.ticket_id == ticket_id))
    return {"ticket_id": ticket_id, "assignee_id": a.assignee_id if a else None}


# ---- comments ----------------------------------------------------------------
def list_comments(db: Session, ticket_id: int, user_id: int) -> list[Comment]:
    _ticket_and_role(db, ticket_id, user_id, "viewer")
    return list(
        db.scalars(
            select(Comment)
            .where(Comment.ticket_id == ticket_id)
            .order_by(Comment.created_at, Comment.id)
        ).all()
    )


def add_comment(db: Session, ticket_id: int, user_id: int, body: str) -> Comment:
    ticket, _ = _ticket_and_role(db, ticket_id, user_id, "member")
    c = Comment(ticket_id=ticket_id, author_id=user_id, body=body.strip())
    if not c.body:
        raise AppError("validation_error", "Comment must not be blank", 422)
    db.add(c)
    db.flush()
    events.emit(
        "comment.added",
        {
            "comment_id": c.id,
            "ticket_id": ticket_id,
            "project_id": ticket["project_id"],
            "actor_id": user_id,
        },
        db,
    )
    db.commit()
    return c


def _comment(db: Session, comment_id: int) -> Comment:
    c = db.get(Comment, comment_id)
    if c is None:
        raise not_found("Comment")
    return c


def edit_comment(db: Session, comment_id: int, user_id: int, body: str) -> Comment:
    c = _comment(db, comment_id)
    _ticket_and_role(db, c.ticket_id, user_id, "viewer")
    if c.author_id != user_id:
        raise forbidden("Only the author can edit a comment")
    c.body = body.strip()
    c.edited_at = datetime.now(UTC)
    db.commit()
    return c


def delete_comment(db: Session, comment_id: int, user_id: int) -> None:
    c = _comment(db, comment_id)
    _, role = _ticket_and_role(db, c.ticket_id, user_id, "viewer")
    if c.author_id != user_id and role != "admin":
        raise forbidden("Only the author or a project admin can delete a comment")
    db.delete(c)
    db.commit()


# ---- activity ----------------------------------------------------------------
def record(db: Session, action: str, payload: dict) -> None:
    db.add(
        Activity(
            project_id=payload["project_id"],
            ticket_id=payload.get("ticket_id"),
            actor_id=payload["actor_id"],
            action=action,
            payload=payload,
        )
    )
    db.flush()


def ticket_activity(db: Session, ticket_id: int, user_id: int) -> list[Activity]:
    _ticket_and_role(db, ticket_id, user_id, "viewer")
    return list(
        db.scalars(
            select(Activity)
            .where(Activity.ticket_id == ticket_id)
            .order_by(Activity.created_at.desc(), Activity.id.desc())
        ).all()
    )


def project_activity(db: Session, project_id: int, user_id: int, page: int, page_size: int) -> dict:
    check_role(db, project_id, user_id, "viewer")
    total = db.scalar(select(func.count()).where(Activity.project_id == project_id))
    rows = db.scalars(
        select(Activity)
        .where(Activity.project_id == project_id)
        .order_by(Activity.created_at.desc(), Activity.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {"items": list(rows), "total": total, "page": page, "page_size": page_size}


# ---- my work and stats ---------------------------------------------------------
def my_assigned(db: Session, user_id: int, status: str | None = None) -> list[dict]:
    rows = db.scalars(
        select(Assignment)
        .where(Assignment.assignee_id == user_id)
        .order_by(Assignment.assigned_at.desc())
    ).all()
    # Only report tickets in projects where the user is still a member.
    rows = [a for a in rows if projects_service.is_member(db, a.project_id, user_id)]
    # A ticket's status is the name of its board column (board.service.get_ticket_columns).
    columns = board_service.get_ticket_columns(db, [a.ticket_id for a in rows])
    items = [
        {"ticket_id": a.ticket_id, "project_id": a.project_id, "status": columns.get(a.ticket_id)}
        for a in rows
    ]
    if status:
        wanted = status.strip().lower()
        items = [i for i in items if (i["status"] or "").lower() == wanted]
    return items


def project_assignees(db: Session, project_id: int, user_id: int) -> list[dict]:
    """One row per assigned ticket of the project: lets the UI show every avatar in one request."""
    check_role(db, project_id, user_id, "viewer")
    rows = db.execute(
        select(Assignment.ticket_id, Assignment.assignee_id)
        .where(Assignment.project_id == project_id)
        .order_by(Assignment.ticket_id)
    ).all()
    return [{"ticket_id": t, "assignee_id": a} for t, a in rows]


def project_stats(db: Session, project_id: int, user_id: int) -> dict:
    check_role(db, project_id, user_id, "viewer")
    tickets = tickets_service.list_project_tickets(db, project_id)
    assigned = dict(
        db.execute(
            select(Assignment.ticket_id, Assignment.assignee_id).where(
                Assignment.project_id == project_id
            )
        ).all()
    )
    per_assignee: dict[int | None, int] = {}
    per_priority: dict[str, int] = {}
    for t in tickets:
        who = assigned.get(t["id"])
        per_assignee[who] = per_assignee.get(who, 0) + 1
        per_priority[t["priority"]] = per_priority.get(t["priority"], 0) + 1
    return {
        "total": len(tickets),
        "unassigned": per_assignee.get(None, 0),
        "per_assignee": [
            {"assignee_id": k, "count": v}
            for k, v in sorted(per_assignee.items(), key=lambda kv: (-kv[1], kv[0] or 0))
            if k is not None
        ],
        "per_priority": [
            {"priority": p, "count": per_priority[p]}
            for p in ("urgent", "high", "medium", "low")
            if p in per_priority
        ],
    }


def purge_ticket(db: Session, ticket_id: int) -> None:
    db.execute(delete(Assignment).where(Assignment.ticket_id == ticket_id))
    db.execute(delete(Comment).where(Comment.ticket_id == ticket_id))


def purge_project(db: Session, project_id: int) -> None:
    """project.deleted listener: removes assignments, comments and activity of the project."""
    ticket_ids = select(Assignment.ticket_id).where(Assignment.project_id == project_id)
    activity_tickets = select(Activity.ticket_id).where(
        Activity.project_id == project_id, Activity.ticket_id.is_not(None)
    )
    db.execute(delete(Comment).where(Comment.ticket_id.in_(ticket_ids.union(activity_tickets))))
    db.execute(delete(Assignment).where(Assignment.project_id == project_id))
    db.execute(delete(Activity).where(Activity.project_id == project_id))
