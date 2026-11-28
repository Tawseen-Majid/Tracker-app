"""Collaboration service: assignments, comments, activity, stats.

Every call is authorised by looking up the ticket's project via tickets.service.get_ticket
and the caller's role via projects.service.get_role (through core.deps.check_role).

Skeleton. TODO(Part 5, Member 5): implement each function; keep names and signatures (other parts call them).
"""

from typing import Any

from sqlalchemy.orm import Session


def set_assignee(db: Session, ticket_id: int, actor_id: int, assignee_id: int | None) -> dict:
    """TODO(Part 5, Member 5): set_assignee."""
    raise NotImplementedError("set_assignee")


def get_assignee(db: Session, ticket_id: int, user_id: int) -> dict:
    """TODO(Part 5, Member 5): get_assignee."""
    raise NotImplementedError("get_assignee")


def list_comments(db: Session, ticket_id: int, user_id: int) -> Any:
    """TODO(Part 5, Member 5): list_comments."""
    raise NotImplementedError("list_comments")


def add_comment(db: Session, ticket_id: int, user_id: int, body: str) -> Any:
    """TODO(Part 5, Member 5): add_comment."""
    raise NotImplementedError("add_comment")


def edit_comment(db: Session, comment_id: int, user_id: int, body: str) -> Any:
    """TODO(Part 5, Member 5): edit_comment."""
    raise NotImplementedError("edit_comment")


def delete_comment(db: Session, comment_id: int, user_id: int) -> None:
    """TODO(Part 5, Member 5): delete_comment."""
    raise NotImplementedError("delete_comment")


def record(db: Session, action: str, payload: dict) -> None:
    """TODO(Part 5, Member 5): record."""
    raise NotImplementedError("record")


def ticket_activity(db: Session, ticket_id: int, user_id: int) -> Any:
    """TODO(Part 5, Member 5): ticket_activity."""
    raise NotImplementedError("ticket_activity")


def project_activity(db: Session, project_id: int, user_id: int, page: int, page_size: int) -> dict:
    """TODO(Part 5, Member 5): project_activity."""
    raise NotImplementedError("project_activity")


def my_assigned(db: Session, user_id: int, status: str | None = None) -> list[dict]:
    """TODO(Part 5, Member 5): my_assigned."""
    raise NotImplementedError("my_assigned")


def project_assignees(db: Session, project_id: int, user_id: int) -> list[dict]:
    """One row per assigned ticket of the project: lets the UI show every avatar in one request."""
    raise NotImplementedError("project_assignees")


def project_stats(db: Session, project_id: int, user_id: int) -> dict:
    """TODO(Part 5, Member 5): project_stats."""
    raise NotImplementedError("project_stats")


def purge_ticket(db: Session, ticket_id: int) -> None:
    """TODO(Part 5, Member 5): purge_ticket."""
    raise NotImplementedError("purge_ticket")


def purge_project(db: Session, project_id: int) -> None:
    """project.deleted listener: removes assignments, comments and activity of the project."""
    raise NotImplementedError("purge_project")
