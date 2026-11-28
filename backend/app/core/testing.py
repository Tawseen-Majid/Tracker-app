"""Helpers for tests (scaffold-provided)."""

import importlib

PARTS = ("auth", "projects", "tickets", "board", "collab")


def as_user(user_id: int) -> dict:
    """Headers that act as the given user while DEV_AUTH=1 (the test default)."""
    return {"X-Dev-User": str(user_id)}


def all_parts_implemented() -> bool:
    """True once every part has set IMPLEMENTED = True in its modules/<part>/__init__.py."""
    return all(
        getattr(importlib.import_module(f"app.modules.{p}"), "IMPLEMENTED", False) for p in PARTS
    )


SKIP_REASON = "skipped until all five parts set IMPLEMENTED = True (see GETTING_STARTED.md)"
