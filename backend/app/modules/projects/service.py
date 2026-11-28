"""Projects & Teams service. get_role and is_member are frozen cross-module contracts.

Skeleton. TODO(Part 2, Member 2): implement each function; keep names and signatures (other parts call them).
"""

from sqlalchemy.orm import Session


def get_role(db: Session, project_id: int, user_id: int) -> str | None:
    """Returns "viewer" | "member" | "admin", or None if not a member.

    FROZEN cross-module contract. Placeholder returns an empty value until implemented.
    """
    return None


def is_member(db: Session, project_id: int, user_id: int) -> bool:
    """TODO(Part 2, Member 2): is_member.

    FROZEN cross-module contract. Placeholder returns an empty value until implemented.
    """
    return False


def create_project(db: Session, user_id: int, key: str, name: str, description: str) -> dict:
    """TODO(Part 2, Member 2): create_project."""
    raise NotImplementedError("create_project")


def list_projects(db: Session, user_id: int) -> list[dict]:
    """TODO(Part 2, Member 2): list_projects."""
    raise NotImplementedError("list_projects")


def get_project(db: Session, project_id: int, role: str) -> dict:
    """TODO(Part 2, Member 2): get_project."""
    raise NotImplementedError("get_project")


def update_project(db: Session, project_id: int, role: str, changes: dict) -> dict:
    """TODO(Part 2, Member 2): update_project."""
    raise NotImplementedError("update_project")


def delete_project(db: Session, project_id: int, actor_id: int | None = None) -> None:
    """TODO(Part 2, Member 2): delete_project."""
    raise NotImplementedError("delete_project")


def list_members(db: Session, project_id: int) -> list[dict]:
    """TODO(Part 2, Member 2): list_members."""
    raise NotImplementedError("list_members")


def add_member(db: Session, project_id: int, actor_id: int, user_id: int, role: str) -> dict:
    """TODO(Part 2, Member 2): add_member."""
    raise NotImplementedError("add_member")


def change_role(db: Session, project_id: int, user_id: int, role: str) -> dict:
    """TODO(Part 2, Member 2): change_role."""
    raise NotImplementedError("change_role")


def remove_member(db: Session, project_id: int, user_id: int) -> None:
    """TODO(Part 2, Member 2): remove_member."""
    raise NotImplementedError("remove_member")
