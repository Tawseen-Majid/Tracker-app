"""End-to-end flow with REAL tokens (DEV_AUTH off): the integration check from the guide."""

import pytest

from app.core.config import settings
from app.core.testing import SKIP_REASON, all_parts_implemented

API = "/api/v1"


@pytest.fixture(autouse=True)
def _real_auth(monkeypatch):
    monkeypatch.setattr(settings, "dev_auth", False)


def signup(c, email, name):
    c.post(f"{API}/auth/register", json={"email": email, "name": name, "password": "password123"})
    r = c.post(f"{API}/auth/login", json={"email": email, "password": "password123"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, r.json()["user"]["id"]


@pytest.mark.skipif(not all_parts_implemented(), reason=SKIP_REASON)
def test_full_flow(anon_client):
    c = anon_client
    ann, ann_id = signup(c, "ann@example.com", "Ann")
    bob, bob_id = signup(c, "bob@example.com", "Bob")

    p = c.post(f"{API}/projects", json={"key": "DEMO", "name": "Demo"}, headers=ann).json()
    pid = p["id"]
    assert c.get(f"{API}/projects/{pid}", headers=bob).status_code == 404
    c.post(f"{API}/projects/{pid}/members", json={"user_id": bob_id, "role": "member"}, headers=ann)
    assert c.get(f"{API}/projects/{pid}", headers=bob).json()["my_role"] == "member"

    t = c.post(f"{API}/projects/{pid}/tickets", json={"title": "Ship it"}, headers=bob).json()
    cols = c.get(f"{API}/projects/{pid}/board", headers=ann).json()["columns"]
    assert cols[0]["cards"][0]["ticket_id"] == t["id"]
    r = c.patch(
        f"{API}/cards/{t['id']}", json={"column_id": cols[2]["id"], "position": 0}, headers=bob
    )
    assert r.status_code == 200

    assert (
        c.put(
            f"{API}/tickets/{t['id']}/assignee", json={"user_id": ann_id}, headers=bob
        ).status_code
        == 200
    )
    c.post(f"{API}/tickets/{t['id']}/comments", json={"body": "Looks good"}, headers=ann)

    assert c.get(f"{API}/me/assigned", headers=ann).json() == [
        {"ticket_id": t["id"], "project_id": pid, "status": "Review"}
    ]
    acts = [a["action"] for a in c.get(f"{API}/tickets/{t['id']}/activity", headers=ann).json()]
    assert set(acts) == {"ticket.created", "ticket.moved", "ticket.assigned", "comment.added"}
    stats = c.get(f"{API}/projects/{pid}/stats", headers=bob).json()
    assert stats["per_assignee"] == [{"assignee_id": ann_id, "count": 1}]
    # header fallback must not work when DEV_AUTH is off
    assert c.get(f"{API}/projects", headers={"X-Dev-User": "1"}).status_code == 401


def test_health(anon_client):
    r = anon_client.get("/api/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}
    assert r.headers["x-request-id"]


def test_error_format_for_unknown_route(anon_client):
    r = anon_client.get(f"{API}/nope")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
