from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require_role
from app.core.errors import AppError
from app.modules.tickets import (
    listeners,  # noqa: F401  (registers event handlers)
    service,
)
from app.modules.tickets.schemas import (
    Priority,
    TicketCreate,
    TicketOut,
    TicketPage,
    TicketType,
    TicketUpdate,
)

router = APIRouter(tags=["tickets"])


@router.post("/projects/{project_id}/tickets", response_model=TicketOut, status_code=201)
def create_ticket(
    project_id: int,
    body: TicketCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
    _: str = Depends(require_role("member")),
):
    return service.create_ticket(db, project_id, user.id, body.model_dump())


@router.get("/projects/{project_id}/tickets", response_model=TicketPage)
def list_tickets(
    project_id: int,
    q: str | None = Query(default=None, max_length=200),
    type: TicketType | None = None,
    priority: Priority | None = None,
    label: str | None = None,
    reporter_id: int | None = None,
    ids: str | None = Query(default=None, description="Comma-separated ticket IDs"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: str = Depends(require_role("viewer")),
):
    id_list = None
    if ids is not None:
        try:
            id_list = [int(x) for x in ids.split(",") if x.strip()]
        except ValueError as exc:
            raise AppError("validation_error", "ids must be comma-separated integers", 422) from exc
    return service.list_tickets(
        db,
        project_id,
        q=q,
        type=type,
        priority=priority,
        label=label,
        reporter_id=reporter_id,
        ids=id_list,
        page=page,
        page_size=page_size,
    )


@router.get("/tickets/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)
):
    return service.get_for_user(db, ticket_id, user.id)


@router.patch("/tickets/{ticket_id}", response_model=TicketOut)
def update_ticket(
    ticket_id: int,
    body: TicketUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    changes = body.model_dump(exclude_unset=True)
    for field in ("title", "type", "priority", "labels", "description"):
        if field in changes and changes[field] is None:
            raise AppError("validation_error", f"{field} cannot be null", 422)
    return service.update_ticket(db, ticket_id, user.id, changes)


@router.delete("/tickets/{ticket_id}", status_code=204)
def delete_ticket(
    ticket_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)
):
    service.delete_ticket(db, ticket_id, user.id)
    return Response(status_code=204)
