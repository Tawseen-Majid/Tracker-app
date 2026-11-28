"""Auth & Users service. get_user and get_users are frozen cross-module contracts.

Skeleton. TODO(Part 1, Member 1): implement each function; keep names and signatures (other parts call them).
"""

from sqlalchemy.orm import Session


def get_user(db: Session, user_id: int) -> dict | None:
    """TODO(Part 1, Member 1): get_user.

    FROZEN cross-module contract. Placeholder returns an empty value until implemented.
    """
    return None


def get_users(db: Session, ids: list[int]) -> list[dict]:
    """TODO(Part 1, Member 1): get_users.

    FROZEN cross-module contract. Placeholder returns an empty value until implemented.
    """
    return []


def register(db: Session, email: str, name: str, password: str) -> dict:
    """TODO(Part 1, Member 1): register."""
    raise NotImplementedError("register")


def login(db: Session, email: str, password: str) -> dict:
    """TODO(Part 1, Member 1): login."""
    raise NotImplementedError("login")


def update_me(
    db: Session, user_id: int, name: str | None, password: str | None, old_password: str | None
) -> dict:
    """TODO(Part 1, Member 1): update_me."""
    raise NotImplementedError("update_me")


def search_users(db: Session, q: str | None, ids: list[int] | None, limit: int = 20) -> list[dict]:
    """TODO(Part 1, Member 1): search_users."""
    raise NotImplementedError("search_users")
