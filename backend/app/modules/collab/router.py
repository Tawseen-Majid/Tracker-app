"""Part 5: Collaboration: HTTP routes. TODO(Part 5, Member 5).

main.py auto-includes `router` under /api/v1. Paths are frozen in contracts/openapi.yaml.
Routes the original design had:

  get("/tickets/{ticket_id}/assignee")
  put("/tickets/{ticket_id}/assignee")
  get("/projects/{project_id}/assignees")
  get("/tickets/{ticket_id}/comments")
  post("/tickets/{ticket_id}/comments")
  patch("/comments/{comment_id}")
  delete("/comments/{comment_id}")
  get("/tickets/{ticket_id}/activity")
  get("/projects/{project_id}/activity")
  get("/me/assigned")
  get("/projects/{project_id}/stats")
"""

from fastapi import APIRouter

from app.modules.collab import listeners  # noqa: F401  (registers event handlers)

router = APIRouter(tags=["collab"])
