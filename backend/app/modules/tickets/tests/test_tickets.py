from app.core import events
from app.core.testing import as_user


def url(pid):
    return f"/api/v1/projects/{pid}/tickets"


def test_create_and_numbering(client, make_project):
    p = make_project()
    a = client.post(url(p["id"]), json={"title": "First"}).json()
    b = client.post(url(p["id"]), json={"title": "Second"}).json()
    assert (a["number"], b["number"]) == (1, 2)
    assert a["reporter_id"] == 1 and a["type"] == "task" and a["priority"] == "medium"
    # numbering is per project
    other = make_project(key="OTH")
    assert client.post(url(other["id"]), json={"title": "x"}).json()["number"] == 1


def test_create_validation_and_labels(client, make_project):
    p = make_project()
    assert client.post(url(p["id"]), json={"title": ""}).status_code == 422
    assert client.post(url(p["id"]), json={"title": "x" * 201}).status_code == 422
    assert client.post(url(p["id"]), json={"title": "x", "type": "epic"}).status_code == 422
    r = client.post(url(p["id"]), json={"title": "x", "labels": [" ui ", "ui", "", "api"]})
    assert r.json()["labels"] == ["ui", "api"]


def test_permissions(client, make_project):
    p = make_project(members={2: "viewer", 3: "member"})
    assert client.post(url(p["id"]), json={"title": "v"}, headers=as_user(2)).status_code == 403
    t = client.post(url(p["id"]), json={"title": "m"}, headers=as_user(3)).json()
    assert client.get(url(p["id"]), headers=as_user(2)).status_code == 200
    # non-members get 404 so existence does not leak
    assert client.get(f"/api/v1/tickets/{t['id']}", headers=as_user(9)).status_code == 404
    assert client.get(url(p["id"]), headers=as_user(9)).status_code == 404
    # viewer cannot edit, member can
    r = client.patch(f"/api/v1/tickets/{t['id']}", json={"title": "z"}, headers=as_user(2))
    assert r.status_code == 403
    r = client.patch(f"/api/v1/tickets/{t['id']}", json={"title": "z"}, headers=as_user(3))
    assert r.status_code == 200


def test_delete_rules(client, make_project, make_ticket):
    p = make_project(members={3: "member", 4: "member"})
    mine = make_ticket(p["id"], user_id=3)
    assert client.delete(f"/api/v1/tickets/{mine['id']}", headers=as_user(4)).status_code == 403
    assert client.delete(f"/api/v1/tickets/{mine['id']}", headers=as_user(3)).status_code == 204
    other = make_ticket(p["id"], user_id=4)
    assert client.delete(f"/api/v1/tickets/{other['id']}").status_code == 204  # admin
    assert client.get(f"/api/v1/tickets/{other['id']}").status_code == 404


def test_filters_and_pagination(client, make_project, make_ticket):
    p = make_project(members={2: "member"})
    pid = p["id"]
    make_ticket(pid, "Login broken", type="bug", priority="urgent", labels=["auth"])
    make_ticket(pid, "Add search", type="story", priority="low", labels=["ui"], user_id=2)
    make_ticket(pid, "Write docs", description="mention login", labels=["docs", "ui"])
    for i in range(22):
        make_ticket(pid, f"Bulk {i}")

    def titles(**params):
        return [t["title"] for t in client.get(url(pid), params=params).json()["items"]]

    assert titles(type="bug") == ["Login broken"]
    assert titles(priority="low") == ["Add search"]
    assert titles(label="ui") == ["Write docs", "Add search"]
    assert titles(q="LOGIN") == ["Write docs", "Login broken"]
    assert titles(reporter_id=2) == ["Add search"]

    page1 = client.get(url(pid), params={"page_size": 10}).json()
    assert page1["total"] == 25 and len(page1["items"]) == 10 and page1["items"][0]["number"] == 25
    page3 = client.get(url(pid), params={"page_size": 10, "page": 3}).json()
    assert len(page3["items"]) == 5

    ids = client.get(url(pid), params={"ids": "1,3"}).json()
    assert sorted(t["id"] for t in ids["items"]) == [1, 3]
    assert client.get(url(pid), params={"ids": "x"}).status_code == 422


def test_update_emits_changes(client, make_project, make_ticket):
    p = make_project()
    t = make_ticket(p["id"], "Old")
    seen = []
    h = events.on("ticket.updated")(lambda payload, db: seen.append(payload))
    try:
        r = client.patch(
            f"/api/v1/tickets/{t['id']}",
            json={"title": "New", "priority": "medium", "due_date": "2026-12-31"},
        )
        client.patch(f"/api/v1/tickets/{t['id']}", json={"title": "New"})  # no-op, no event
    finally:
        events._handlers["ticket.updated"].remove(h)
    assert r.json()["title"] == "New" and r.json()["due_date"] == "2026-12-31"
    assert seen == [
        {
            "ticket_id": t["id"],
            "project_id": p["id"],
            "actor_id": 1,
            "changes": {"title": ["Old", "New"], "due_date": [None, "2026-12-31"]},
        }
    ]
    assert client.patch(f"/api/v1/tickets/{t['id']}", json={"title": None}).status_code == 422


def test_created_and_deleted_events(client, make_project):
    p = make_project()
    seen = []
    h1 = events.on("ticket.created")(lambda payload, db: seen.append(("c", payload)))
    h2 = events.on("ticket.deleted")(lambda payload, db: seen.append(("d", payload)))
    try:
        t = client.post(url(p["id"]), json={"title": "Hello"}).json()
        client.delete(f"/api/v1/tickets/{t['id']}")
    finally:
        events._handlers["ticket.created"].remove(h1)
        events._handlers["ticket.deleted"].remove(h2)
    expected = {"ticket_id": t["id"], "project_id": p["id"], "actor_id": 1, "title": "Hello"}
    assert seen == [("c", expected), ("d", expected)]


def test_service_contracts(db, make_project, make_ticket):
    from app.modules.tickets import service

    p = make_project()
    t = make_ticket(p["id"], "Hi", priority="high")
    brief = service.get_ticket(db, t["id"])
    assert brief == {
        "id": t["id"],
        "project_id": p["id"],
        "number": 1,
        "title": "Hi",
        "priority": "high",
        "type": "task",
        "reporter_id": 1,
    }
    assert service.get_ticket(db, 999) is None
    assert service.list_project_tickets(db, p["id"]) == [brief]
