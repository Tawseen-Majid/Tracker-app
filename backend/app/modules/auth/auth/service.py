"""Auth & Users service. get_user and get_users are frozen cross-module contracts."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core import events
from app.core.errors import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth.models import User


def _to_dict(u: User) -> dict:
    return {"id": u.id, "email": u.email, "name": u.name}  # never the password hash


# ---- frozen contracts -------------------------------------------------------
def get_user(db: Session, user_id: int) -> dict | None:
    u = db.get(User, user_id)
    return _to_dict(u) if u else None


def get_users(db: Session, ids: list[int]) -> list[dict]:
    if not ids:
        return []
    rows = db.scalars(select(User).where(User.id.in_(ids)).order_by(User.id)).all()
    return [_to_dict(u) for u in rows]


# ---- module logic ------------------------------------------------------------
def register(db: Session, email: str, name: str, password: str) -> dict:
    email = email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise AppError("email_taken", "An account with this email already exists", 409)
    user = User(email=email, name=name, password_hash=hash_password(password))
    db.add(user)
    db.flush()
    events.emit("user.registered", {"user_id": user.id, "email": user.email}, db)
    db.commit()
    return _to_dict(user)


def login(db: Session, email: str, password: str) -> dict:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if not user or not verify_password(password, user.password_hash):
        raise AppError("invalid_credentials", "Email or password is incorrect", 401)
    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
        "user": _to_dict(user),
    }


def update_me(
    db: Session,
    user_id: int,
    name: str | None,
    password: str | None,
    old_password: str | None,
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise AppError("not_found", "User not found", 404)
    if name is not None:
        user.name = name.strip()
    if password is not None:
        if not old_password or not verify_password(old_password, user.password_hash):
            raise AppError("invalid_password", "Current password is incorrect", 400)
        user.password_hash = hash_password(password)
    db.commit()
    return _to_dict(user)


def search_users(db: Session, q: str | None, ids: list[int] | None, limit: int = 20) -> list[dict]:
    if ids:
        return get_users(db, ids[:100])
    stmt = select(User).order_by(User.name).limit(limit)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(User.name).like(like), User.email.like(like)))
    return [_to_dict(u) for u in db.scalars(stmt).all()]
