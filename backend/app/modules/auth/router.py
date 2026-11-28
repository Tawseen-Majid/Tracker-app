"""Part 1: Auth & Users: HTTP routes. TODO(Part 1, Member 1).

main.py auto-includes `router` under /api/v1. Paths are frozen in contracts/openapi.yaml.
Routes the original design had:

  post("/auth/register")
  post("/auth/login")
  get("/users/me")
  patch("/users/me")
  get("/users")
"""

from fastapi import APIRouter

router = APIRouter(tags=["auth"])
