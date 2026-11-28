"""Part 3: Tickets: HTTP routes. TODO(Part 3, Member 3).

main.py auto-includes `router` under /api/v1. Paths are frozen in contracts/openapi.yaml.
Routes the original design had:

  post("/projects/{project_id}/tickets")
  get("/projects/{project_id}/tickets")
  get("/tickets/{ticket_id}")
  patch("/tickets/{ticket_id}")
  delete("/tickets/{ticket_id}")
"""

from fastapi import APIRouter

from app.modules.tickets import listeners  # noqa: F401  (registers event handlers)

router = APIRouter(tags=["tickets"])
