from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from app.modules.collab import (
    listeners,  # noqa: F401  (registers event handlers)
    service,
)
from app.modules.collab.schemas import (
    ActivityOut,
    ActivityPage,
    AssignedItem,
    AssigneeIn,
    AssigneeOut,
    CommentIn,
    CommentOut,
    ProjectAssignee,
    StatsOut,
)

router = APIRouter(tags=["collab"])


@router.get("/tickets/{ticket_id}/assignee", response_model=AssigneeOut)
def get_assignee(
    ticket_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)
):
    return service.get_assignee(db, ticket_id, user.id)


@router.put("/tickets/{ticket_id}/assignee", response_model=AssigneeOut)
def set_assignee(
    ticket_id: int,
    body: AssigneeIn,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    return service.set_assignee(db, ticket_id, user.id, body.user_id)


@router.get("/projects/{project_id}/assignees", response_model=list[ProjectAssignee])
def project_assignees(
    project_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)
):
    return service.project_assignees(db, project_id, user.id)


@router.get("/tickets/{ticket_id}/comments", response_model=list[CommentOut])
def list_comments(
    ticket_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)
):
    return service.list_comments(db, ticket_id, user.id)


@router.post("/tickets/{ticket_id}/comments", response_model=CommentOut, status_code=201)
def add_comment(
    ticket_id: int,
    body: CommentIn,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    return service.add_comment(db, ticket_id, user.id, body.body)


@router.patch("/comments/{comment_id}", response_model=CommentOut)
def edit_comment(
    comment_id: int,
    body: CommentIn,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    return service.edit_comment(db, comment_id, user.id, body.body)


@router.delete("/comments/{comment_id}", status_code=204)
def delete_comment(
    comment_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)
):
    service.delete_comment(db, comment_id, user.id)
    return Response(status_code=204)


@router.get("/tickets/{ticket_id}/activity", response_model=list[ActivityOut])
def ticket_activity(
    ticket_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)
):
    return service.ticket_activity(db, ticket_id, user.id)


@router.get("/projects/{project_id}/activity", response_model=ActivityPage)
def project_activity(
    project_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    return service.project_activity(db, project_id, user.id, page, page_size)


@router.get("/me/assigned", response_model=list[AssignedItem])
def my_assigned(
    status: str | None = Query(
        default=None, description="Only tickets whose board column has this name (case-insensitive)"
    ),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    return service.my_assigned(db, user.id, status)


@router.get("/projects/{project_id}/stats", response_model=StatsOut)
def project_stats(
    project_id: int, db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)
):
    return service.project_stats(db, project_id, user.id)
