from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, check_role, get_current_user, require_role
from app.core.errors import not_found
from app.modules.board import (
    listeners,  # noqa: F401  (registers event handlers)
    service,
)
from app.modules.board.models import Card
from app.modules.board.schemas import (
    BoardOut,
    CardMove,
    ColumnCreate,
    ColumnOrder,
    ColumnUpdate,
)

router = APIRouter(tags=["board"])


def _col(c) -> dict:
    return {"id": c.id, "name": c.name, "position": c.position, "cards": []}


@router.get("/projects/{project_id}/board", response_model=BoardOut)
def get_board(
    project_id: int, db: Session = Depends(get_db), _: str = Depends(require_role("viewer"))
):
    return service.get_board(db, project_id)


@router.patch("/cards/{ticket_id}")
def move_card(
    ticket_id: int,
    body: CardMove,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    card = db.scalar(select(Card).where(Card.ticket_id == ticket_id))
    if card is None:
        raise not_found("Card")
    check_role(db, card.project_id, user.id, "member")
    return service.move_card(db, ticket_id, user.id, body.column_id, body.position)


@router.post("/projects/{project_id}/columns", status_code=201)
def create_column(
    project_id: int,
    body: ColumnCreate,
    db: Session = Depends(get_db),
    _: str = Depends(require_role("admin")),
):
    return _col(service.create_column(db, project_id, body.name))


@router.put("/projects/{project_id}/columns/order", status_code=204)
def reorder_columns(
    project_id: int,
    body: ColumnOrder,
    db: Session = Depends(get_db),
    _: str = Depends(require_role("admin")),
):
    service.reorder_columns(db, project_id, body.column_ids)
    return Response(status_code=204)


@router.patch("/projects/{project_id}/columns/{column_id}")
def rename_column(
    project_id: int,
    column_id: int,
    body: ColumnUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(require_role("admin")),
):
    return _col(service.rename_column(db, project_id, column_id, body.name))


@router.delete("/projects/{project_id}/columns/{column_id}", status_code=204)
def delete_column(
    project_id: int,
    column_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_role("admin")),
):
    service.delete_column(db, project_id, column_id)
    return Response(status_code=204)
