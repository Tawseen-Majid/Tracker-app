"""Part 4: Board: HTTP routes. TODO(Part 4, Member 4).

main.py auto-includes `router` under /api/v1. Paths are frozen in contracts/openapi.yaml.
Routes the original design had:

  get("/projects/{project_id}/board")
  patch("/cards/{ticket_id}"))
  post("/projects/{project_id}/columns")
  put("/projects/{project_id}/columns/order")
  patch("/projects/{project_id}/columns/{column_id}"))
  delete("/projects/{project_id}/columns/{column_id}")
"""

from fastapi import APIRouter

from app.modules.board import listeners  # noqa: F401  (registers event handlers)

router = APIRouter(tags=["board"])
