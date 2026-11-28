"""Shared FastAPI dependencies. Frozen: owners never change these signatures."""

from dataclasses import dataclass

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.errors import AppError, forbidden, not_found
from app.core.security import decode_access_token

ROLE_ORDER = {"viewer": 1, "member": 2, "admin": 3}


@dataclass
class CurrentUser:
    id: int
    email: str
    name: str


def _unauthorized() -> AppError:
    return AppError("unauthorized", "Missing or invalid credentials", 401)


def get_current_user(
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
    x_dev_user: str | None = Header(default=None),
) -> CurrentUser:
    from app.modules.auth import service as auth_service

    if authorization and authorization.lower().startswith("bearer "):
        user_id = decode_access_token(authorization[7:].strip())
        if user_id is None:
            raise _unauthorized()
        user = auth_service.get_user(db, user_id)
        if user is None:
            raise _unauthorized()
        return CurrentUser(**user)

    if settings.dev_auth and x_dev_user and x_dev_user.isdigit():
        uid = int(x_dev_user)
        user = auth_service.get_user(db, uid)
        if user:
            return CurrentUser(**user)
        return CurrentUser(id=uid, email=f"dev{uid}@example.local", name=f"Dev User {uid}")

    raise _unauthorized()


def has_role(role: str | None, min_role: str) -> bool:
    return role is not None and ROLE_ORDER[role] >= ROLE_ORDER[min_role]


def check_role(db: Session, project_id: int, user_id: int, min_role: str = "viewer") -> str:
    """Returns the user's role. Non-members get 404 so existence does not leak."""
    from app.modules.projects import service as projects_service

    role = projects_service.get_role(db, project_id, user_id)
    if role is None:
        raise not_found("Project")
    if not has_role(role, min_role):
        raise forbidden(f"Requires role {min_role} or higher")
    return role


def require_role(min_role: str):
    """Dependency for routes with a {project_id} path parameter."""

    def dep(
        project_id: int,
        db: Session = Depends(get_db),
        user: CurrentUser = Depends(get_current_user),
    ) -> str:
        return check_role(db, project_id, user.id, min_role)

    return dep
