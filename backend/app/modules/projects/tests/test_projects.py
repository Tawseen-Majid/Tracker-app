import pytest

from app.core import events
from app.core.testing import as_user

BASE = "/api/v1/projects"


def test_create_makes_creator_admin(client):
    r = client.post(BASE, json={"key": "TRK", "name": "Tracker", "description": "d"})
    assert r.status_code == 201
    p = r.json()
    assert p["my_role"] == "admin" and p["key"] == "TRK" and p["created_by"] == 1
    members = client.get(f"{BASE}/{p['id']}/members").json()
    assert members == [{"user_id": 1, "role": "admin"}]


@pytest.mark.parametrize("key", ["T", "TOOLONG", "trk", "T1"])
def test_key_validation(client, key):
    assert client.post(BASE, json={"key": key, "name": "x"}).status_code == 422


def test_duplicate_key(client, make_project):
    make_project()
    r = client.post(BASE, json={"key": "TRK", "name": "Other"})
    assert r.status_code == 409


def test_list_only_mine_with_role(client, make_project):
    p = make_project(members={2: "viewer"})
    make_project(key="OTH", name="Other")
    assert [x["key"] for x in client.get(BASE).json()] == ["OTH", "TRK"]
    mine = client.get(BASE, headers=as_user(2)).json()
    assert [(x["id"], x["my_role"]) for x in mine] == [(p["id"], "viewer")]
    assert client.get(BASE, headers=as_user(3)).json() == []


ROLE_MATRIX = [
    # (role, method, path_suffix, json, expected_status)
    ("viewer", "get", "", None, 200),
    ("viewer", "patch", "", {"name": "N"}, 403),
    ("member", "patch", "", {"name": "N"}, 403),
    ("admin", "patch", "", {"name": "N"}, 200),
    ("viewer", "get", "/members", None, 200),
    ("member", "post", "/members", {"user_id": 9, "role": "member"}, 403),
    ("admin", "post", "/members", {"user_id": 9, "role": "member"}, 201),
    ("member", "delete", "", None, 403),
]


@pytest.mark.parametrize("role,method,suffix,body,expected", ROLE_MATRIX)
def test_role_matrix(client, make_project, role, method, suffix, body, expected):
    p = make_project(members={2: "viewer", 3: "member", 4: "admin"})
    uid = {"viewer": 2, "member": 3, "admin": 4}[role]
    kwargs = {"headers": as_user(uid)}
    if body is not None:
        kwargs["json"] = body
    r = getattr(client, method)(f"{BASE}/{p['id']}{suffix}", **kwargs)
    assert r.status_code == expected, r.text


def test_non_member_gets_404(client, make_project):
    p = make_project()
    r = client.get(f"{BASE}/{p['id']}", headers=as_user(99))
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"
    assert client.get(f"{BASE}/12345").status_code == 404


def test_update_and_delete(client, make_project):
    p = make_project()
    r = client.patch(f"{BASE}/{p['id']}", json={"description": "new"})
    assert r.json()["description"] == "new" and r.json()["name"] == "Tracker"
    assert client.delete(f"{BASE}/{p['id']}").status_code == 204
    assert client.get(f"{BASE}/{p['id']}").status_code == 404


def test_member_management(client, make_project):
    p = make_project()
    pid = p["id"]
    assert client.post(f"{BASE}/{pid}/members", json={"user_id": 2}).json()["role"] == "member"
    assert client.post(f"{BASE}/{pid}/members", json={"user_id": 2}).status_code == 409
    r = client.patch(f"{BASE}/{pid}/members/2", json={"role": "admin"})
    assert r.json() == {"user_id": 2, "role": "admin"}
    assert client.patch(f"{BASE}/{pid}/members/77", json={"role": "admin"}).status_code == 404
    assert client.delete(f"{BASE}/{pid}/members/2").status_code == 204
    assert client.delete(f"{BASE}/{pid}/members/2").status_code == 404


def test_last_admin_rule(client, make_project):
    p = make_project()
    pid = p["id"]
    r = client.patch(f"{BASE}/{pid}/members/1", json={"role": "member"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "last_admin"
    assert client.delete(f"{BASE}/{pid}/members/1").status_code == 409
    client.post(f"{BASE}/{pid}/members", json={"user_id": 2, "role": "admin"})
    assert client.patch(f"{BASE}/{pid}/members/1", json={"role": "member"}).status_code == 200


def test_events_emitted(client):
    seen = []
    h1 = events.on("project.created")(lambda p, db: seen.append(("created", p)))
    h2 = events.on("project.member_added")(lambda p, db: seen.append(("added", p)))
    try:
        pid = client.post(BASE, json={"key": "EV", "name": "Ev"}).json()["id"]
        client.post(f"{BASE}/{pid}/members", json={"user_id": 5, "role": "viewer"})
    finally:
        events._handlers["project.created"].remove(h1)
        events._handlers["project.member_added"].remove(h2)
    assert ("created", {"project_id": pid, "actor_id": 1, "key": "EV"}) in seen
    assert ("added", {"project_id": pid, "actor_id": 1, "user_id": 5, "role": "viewer"}) in seen


def test_service_contracts(db, make_project):
    from app.modules.projects import service

    p = make_project(members={2: "viewer"})
    assert service.get_role(db, p["id"], 1) == "admin"
    assert service.get_role(db, p["id"], 2) == "viewer"
    assert service.get_role(db, p["id"], 3) is None
    assert service.is_member(db, p["id"], 2) is True
    assert service.is_member(db, p["id"], 3) is False


def test_delete_project_removes_every_related_row(client, make_project, make_ticket, db):
    from sqlalchemy import func, select

    from app.modules.board.models import Card, Column
    from app.modules.collab.models import Activity, Assignment, Comment
    from app.modules.tickets.models import Ticket

    p = make_project(members={2: "member"})
    t = make_ticket(p["id"])
    client.put(f"/api/v1/tickets/{t['id']}/assignee", json={"user_id": 2})
    client.post(f"/api/v1/tickets/{t['id']}/comments", json={"body": "hi"})
    keep = make_project(key="KEEP")
    make_ticket(keep["id"])
    assert client.delete(f"/api/v1/projects/{p['id']}").status_code == 204
    for model in (Ticket, Card, Column, Assignment, Activity):
        assert db.scalar(select(func.count()).where(model.project_id == p["id"])) == 0
    assert db.scalar(select(func.count()).where(Comment.ticket_id == t["id"])) == 0
    assert db.scalar(select(func.count()).where(Ticket.project_id == keep["id"])) == 1
    assert client.delete(f"/api/v1/projects/{p['id']}").status_code == 404
