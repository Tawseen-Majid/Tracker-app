from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import CurrentUser, get_current_user
from app.core.errors import AppError
from app.modules.auth import service
from app.modules.auth.schemas import LoginIn, RegisterIn, TokenOut, UserOut, UserUpdate

router = APIRouter(tags=["auth"])


@router.post("/auth/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    return service.register(db, body.email, body.name, body.password)


@router.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    return service.login(db, body.email, body.password)


@router.get("/users/me", response_model=UserOut)
def me(user: CurrentUser = Depends(get_current_user)):
    return user


@router.patch("/users/me", response_model=UserOut)
def update_me(
    body: UserUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
):
    return service.update_me(db, user.id, body.name, body.password, body.old_password)


@router.get("/users", response_model=list[UserOut])
def list_users(
    q: str | None = Query(default=None, max_length=100),
    ids: str | None = Query(default=None, description="Comma-separated user IDs"),
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(get_current_user),
):
    id_list = None
    if ids:
        try:
            id_list = [int(x) for x in ids.split(",") if x.strip()]
        except ValueError as exc:
            raise AppError("validation_error", "ids must be comma-separated integers", 422) from exc
    return service.search_users(db, q, id_list)
