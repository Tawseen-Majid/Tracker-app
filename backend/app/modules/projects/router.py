from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user, require_role
from app.modules.projects import service
from app.modules.projects.schemas import (
    MemberIn,
    MemberOut,
    MemberUpdate,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
)

router = APIRouter(tags=["projects"])


@router.post("/projects", response_model=ProjectOut, status_code=201)
def create_project(
    body: ProjectCreate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    return service.create_project(db, user.id, body.key, body.name, body.description)


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    return service.list_projects(db, user.id)


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int, db: Session = Depends(get_db), role: str = Depends(require_role("viewer"))
):
    return service.get_project(db, project_id, role)


@router.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    body: ProjectUpdate,
    db: Session = Depends(get_db),
    role: str = Depends(require_role("admin")),
):
    return service.update_project(db, project_id, role, body.model_dump(exclude_unset=True))


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
    _: str = Depends(require_role("admin")),
):
    service.delete_project(db, project_id, user.id)
    return Response(status_code=204)


@router.get("/projects/{project_id}/members", response_model=list[MemberOut])
def list_members(
    project_id: int, db: Session = Depends(get_db), _: str = Depends(require_role("viewer"))
):
    return service.list_members(db, project_id)


@router.post("/projects/{project_id}/members", response_model=MemberOut, status_code=201)
def add_member(
    project_id: int,
    body: MemberIn,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
    _: str = Depends(require_role("admin")),
):
    return service.add_member(db, project_id, user.id, body.user_id, body.role)


@router.patch("/projects/{project_id}/members/{user_id}", response_model=MemberOut)
def change_role(
    project_id: int,
    user_id: int,
    body: MemberUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(require_role("admin")),
):
    return service.change_role(db, project_id, user_id, body.role)


@router.delete("/projects/{project_id}/members/{user_id}", status_code=204)
def remove_member(
    project_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_role("admin")),
):
    service.remove_member(db, project_id, user_id)
    return Response(status_code=204)
