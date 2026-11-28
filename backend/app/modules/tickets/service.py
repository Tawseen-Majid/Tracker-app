"""Tickets service. get_ticket and list_project_tickets are frozen cross-module contracts.

Skeleton. TODO(Part 3, Member 3): implement each function; keep names and signatures (other parts call them).
"""

from typing import Any

from sqlalchemy.orm import Session


def get_ticket(db: Session, ticket_id: int) -> dict | None:
    """{id, project_id, number, title, priority, type, reporter_id} or None.

    FROZEN cross-module contract. Placeholder returns an empty value until implemented.
    """
    return None


def list_project_tickets(db: Session, project_id: int) -> list[dict]:
    """Same shape as get_ticket, for every ticket in the project, ordered by number.

    FROZEN cross-module contract. Placeholder returns an empty value until implemented.
    """
    return []


def create_ticket(db: Session, project_id: int, user_id: int, data: dict) -> Any:
    """TODO(Part 3, Member 3): create_ticket."""
    raise NotImplementedError("create_ticket")


def list_tickets(
    db: Session,
    project_id: int,
    *,
    q: str | None = None,
    type: str | None = None,
    priority: str | None = None,
    label: str | None = None,
    reporter_id: int | None = None,
    ids: list[int] | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """TODO(Part 3, Member 3): list_tickets."""
    raise NotImplementedError("list_tickets")


def get_for_user(db: Session, ticket_id: int, user_id: int) -> Any:
    """TODO(Part 3, Member 3): get_for_user."""
    raise NotImplementedError("get_for_user")


def update_ticket(db: Session, ticket_id: int, user_id: int, changes: dict) -> Any:
    """TODO(Part 3, Member 3): update_ticket."""
    raise NotImplementedError("update_ticket")


def delete_ticket(db: Session, ticket_id: int, user_id: int) -> None:
    """TODO(Part 3, Member 3): delete_ticket."""
    raise NotImplementedError("delete_ticket")


def delete_project_tickets(db: Session, project_id: int) -> None:
    """project.deleted listener: removes every ticket of the project (no per-ticket events)."""
    raise NotImplementedError("delete_project_tickets")
