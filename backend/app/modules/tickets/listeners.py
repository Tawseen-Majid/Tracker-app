"""Event handlers. Imported by router.py so they register at startup."""

from app.core.events import on
from app.modules.tickets import service


@on("project.deleted")
def _project_deleted(payload: dict, db) -> None:
    service.delete_project_tickets(db, payload["project_id"])
