"""Part 2: Projects & Teams: HTTP routes. TODO(Part 2, Member 2).

main.py auto-includes `router` under /api/v1. Paths are frozen in contracts/openapi.yaml.
Routes the original design had:

  post("/projects")
  get("/projects")
  get("/projects/{project_id}")
  patch("/projects/{project_id}")
  delete("/projects/{project_id}")
  get("/projects/{project_id}/members")
  post("/projects/{project_id}/members")
  patch("/projects/{project_id}/members/{user_id}")
  delete("/projects/{project_id}/members/{user_id}")
"""

from fastapi import APIRouter

router = APIRouter(tags=["projects"])
