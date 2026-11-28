"""Scaffold-provided test setup. Every part writes its tests against these fixtures.

Tests run on in-memory SQLite with DEV_AUTH on, so a part can act as any user by
sending the header X-Dev-User: <id> without depending on the Auth part.
"""

import os

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ.setdefault("JWT_SECRET", "test-secret-not-used-anywhere-else-0123456789")
os.environ["DEV_AUTH"] = "1"
os.environ["LOG_LEVEL"] = "WARNING"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.core.testing import as_user  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_db():
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    with TestClient(app, headers=as_user(1)) as c:
        yield c


@pytest.fixture
def anon_client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def make_project(client):
    """Creates a project as user 1 (admin) and optionally adds members {user_id: role}."""

    def _make(key="TRK", name="Tracker", members=None):
        r = client.post("/api/v1/projects", json={"key": key, "name": name})
        assert r.status_code == 201, r.text
        project = r.json()
        for uid, role in (members or {}).items():
            r2 = client.post(
                f"/api/v1/projects/{project['id']}/members", json={"user_id": uid, "role": role}
            )
            assert r2.status_code == 201, r2.text
        return project

    return _make


@pytest.fixture
def make_ticket(client):
    def _make(project_id, title="A ticket", user_id=1, **fields):
        r = client.post(
            f"/api/v1/projects/{project_id}/tickets",
            json={"title": title, **fields},
            headers=as_user(user_id),
        )
        assert r.status_code == 201, r.text
        return r.json()

    return _make
