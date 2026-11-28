"""In-process event bus.

Handlers run synchronously inside the caller's DB session, so the caller's
db.commit() afterwards commits the change and all side effects together.
Event names and payload shapes are frozen in contracts/events.md.
"""

from collections import defaultdict
from collections.abc import Callable

EVENTS = {
    "user.registered",
    "project.created",
    "project.member_added",
    "project.deleted",
    "ticket.created",
    "ticket.updated",
    "ticket.deleted",
    "ticket.moved",
    "ticket.assigned",
    "comment.added",
}

_handlers: dict[str, list[Callable]] = defaultdict(list)


def on(name: str):
    if name not in EVENTS:
        raise ValueError(f"Unknown event {name!r}")

    def deco(fn):
        if fn not in _handlers[name]:
            _handlers[name].append(fn)
        return fn

    return deco


def emit(name: str, payload: dict, db) -> None:
    if name not in EVENTS:
        raise ValueError(f"Unknown event {name!r}")
    for fn in list(_handlers[name]):
        fn(payload, db)
