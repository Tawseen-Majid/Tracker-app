"""Writes an activity row for every domain event. Imported by router.py."""

from app.core.events import on
from app.modules.collab import service

ACTIVITY_EVENTS = [
    "project.created",
    "project.member_added",
    "ticket.created",
    "ticket.updated",
    "ticket.moved",
    "ticket.deleted",
    "ticket.assigned",
    "comment.added",
]


def _make_handler(name: str):
    def handler(payload: dict, db) -> None:
        service.record(db, name, payload)
        if name == "ticket.deleted":
            service.purge_ticket(db, payload["ticket_id"])

    handler.__name__ = "activity_" + name.replace(".", "_")
    return handler


for _name in ACTIVITY_EVENTS:
    on(_name)(_make_handler(_name))


@on("project.deleted")
def _project_deleted(payload: dict, db) -> None:
    service.purge_project(db, payload["project_id"])
