"""Board service.

Skeleton. TODO(Part 4, Member 4): implement each function; keep names and signatures (other parts call them).
"""

from typing import Any

from sqlalchemy.orm import Session

DEFAULT_COLUMNS = ["To Do", "In Progress", "Review", "Done"]


def get_ticket_columns(db: Session, ticket_ids: list[int]) -> dict[int, str]:
    """{ticket_id: column name} for the given tickets. Tickets without a card are left out.

    The board column is the ticket's status (To Do, In Progress, ...).

    FROZEN cross-module contract. Placeholder returns an empty value until implemented.
    """
    return {}


def seed_columns(db: Session, project_id: int) -> None:
    """TODO(Part 4, Member 4): seed_columns."""
    raise NotImplementedError("seed_columns")


def add_card(db: Session, project_id: int, ticket_id: int) -> None:
    """Puts a ticket at the end of the first column (idempotent)."""
    raise NotImplementedError("add_card")


def remove_card(db: Session, ticket_id: int) -> None:
    """TODO(Part 4, Member 4): remove_card."""
    raise NotImplementedError("remove_card")


def get_board(db: Session, project_id: int) -> dict:
    """Returns the board. Heals missing columns/cards (e.g. tickets created before listeners ran)."""
    raise NotImplementedError("get_board")


def move_card(db: Session, ticket_id: int, actor_id: int, column_id: int, position: int) -> dict:
    """TODO(Part 4, Member 4): move_card."""
    raise NotImplementedError("move_card")


def create_column(db: Session, project_id: int, name: str) -> Any:
    """TODO(Part 4, Member 4): create_column."""
    raise NotImplementedError("create_column")


def rename_column(db: Session, project_id: int, column_id: int, name: str) -> Any:
    """TODO(Part 4, Member 4): rename_column."""
    raise NotImplementedError("rename_column")


def delete_column(db: Session, project_id: int, column_id: int) -> None:
    """TODO(Part 4, Member 4): delete_column."""
    raise NotImplementedError("delete_column")


def reorder_columns(db: Session, project_id: int, column_ids: list[int]) -> None:
    """TODO(Part 4, Member 4): reorder_columns."""
    raise NotImplementedError("reorder_columns")


def delete_project_board(db: Session, project_id: int) -> None:
    """TODO(Part 4, Member 4): delete_project_board."""
    raise NotImplementedError("delete_project_board")
