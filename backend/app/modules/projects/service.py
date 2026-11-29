"""Projects & Teams service. get_role and is_member are frozen cross-module contracts."""

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core import events
from app.core.errors import AppError, not_found
from app.modules.projects.models import Project, ProjectMember


# ---- frozen contracts -------------------------------------------------------
def get_role(db: Session, project_id: int, user_id: int) -> str | None:
    """Returns "viewer" | "member" | "admin", or None if not a member."""
    return db.scalar(
        select(ProjectMember.role).where(
            ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
        )
    )


def is_member(db: Session, project_id: int, user_id: int) -> bool:
    return get_role(db, project_id, user_id) is not None


# ---- module logic ------------------------------------------------------------
def _out(p: Project, role: str) -> dict:
    return {
        "id": p.id,
        "key": p.key,
        "name": p.name,
        "description": p.description,
        "created_by": p.created_by,
        "created_at": p.created_at,
        "my_role": role,
    }


def create_project(db: Session, user_id: int, key: str, name: str, description: str) -> dict:
    if db.scalar(select(Project).where(Project.key == key)):
        raise AppError("key_taken", f"Project key {key} is already used", 409)
    p = Project(key=key, name=name.strip(), description=description, created_by=user_id)
    db.add(p)
    db.flush()
    db.add(ProjectMember(project_id=p.id, user_id=user_id, role="admin"))
    db.flush()
    events.emit("project.created", {"project_id": p.id, "actor_id": user_id, "key": key}, db)
    db.commit()
    return _out(p, "admin")


def list_projects(db: Session, user_id: int) -> list[dict]:
    rows = db.execute(
        select(Project, ProjectMember.role)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == user_id)
        .order_by(Project.name)
    ).all()
    return [_out(p, role) for p, role in rows]


def get_project(db: Session, project_id: int, role: str) -> dict:
    p = db.get(Project, project_id)
    if p is None:
        raise not_found("Project")
    return _out(p, role)


def update_project(db: Session, project_id: int, role: str, changes: dict) -> dict:
    p = db.get(Project, project_id)
    if p is None:
        raise not_found("Project")
    for field, value in changes.items():
        setattr(p, field, value)
    db.commit()
    return _out(p, role)


def delete_project(db: Session, project_id: int, actor_id: int | None = None) -> None:
    p = db.get(Project, project_id)
    if p is None:
        raise not_found("Project")
    # Other modules delete their rows for this project in the same transaction.
    events.emit(
        "project.deleted", {"project_id": project_id, "actor_id": actor_id, "key": p.key}, db
    )
    db.execute(delete(ProjectMember).where(ProjectMember.project_id == project_id))
    db.execute(delete(Project).where(Project.id == project_id))
    db.commit()


def list_members(db: Session, project_id: int) -> list[dict]:
    rows = db.scalars(
        select(ProjectMember)
        .where(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.user_id)
    ).all()
    return [{"user_id": m.user_id, "role": m.role} for m in rows]


def _admin_count(db: Session, project_id: int) -> int:
    return db.scalar(
        select(func.count()).where(
            ProjectMember.project_id == project_id, ProjectMember.role == "admin"
        )
    )


def _member(db: Session, project_id: int, user_id: int) -> ProjectMember:
    m = db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
        )
    )
    if m is None:
        raise not_found("Member")
    return m


def add_member(db: Session, project_id: int, actor_id: int, user_id: int, role: str) -> dict:
    if get_role(db, project_id, user_id) is not None:
        raise AppError("already_member", "User is already a member of this project", 409)
    db.add(ProjectMember(project_id=project_id, user_id=user_id, role=role))
    db.flush()
    events.emit(
        "project.member_added",
        {"project_id": project_id, "actor_id": actor_id, "user_id": user_id, "role": role},
        db,
    )
    db.commit()
    return {"user_id": user_id, "role": role}


def change_role(db: Session, project_id: int, user_id: int, role: str) -> dict:
    m = _member(db, project_id, user_id)
    if m.role == "admin" and role != "admin" and _admin_count(db, project_id) == 1:
        raise AppError("last_admin", "A project must keep at least one admin", 409)
    m.role = role
    db.commit()
    return {"user_id": user_id, "role": role}


def remove_member(db: Session, project_id: int, user_id: int) -> None:
    m = _member(db, project_id, user_id)
    if m.role == "admin" and _admin_count(db, project_id) == 1:
        raise AppError("last_admin", "A project must keep at least one admin", 409)
    db.delete(m)
    db.commit()
