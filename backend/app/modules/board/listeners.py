"""Event handlers. Imported by router.py so they register at startup."""

from app.core.events import on
from app.modules.board import service


@on("project.created")
def _project_created(payload: dict, db) -> None:
    service.seed_columns(db, payload["project_id"])


@on("ticket.created")
def _ticket_created(payload: dict, db) -> None:
    service.add_card(db, payload["project_id"], payload["ticket_id"])


@on("ticket.deleted")
def _ticket_deleted(payload: dict, db) -> None:
    service.remove_card(db, payload["ticket_id"])


@on("project.deleted")
def _project_deleted(payload: dict, db) -> None:
    service.delete_project_board(db, payload["project_id"])
