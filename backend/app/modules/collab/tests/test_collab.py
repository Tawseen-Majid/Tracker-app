from app.core.testing import as_user

T = "/api/v1/tickets"


def setup_ticket(make_project, make_ticket, **kw):
    p = make_project(members={2: "member", 3: "viewer"})
    t = make_ticket(p["id"], **kw)
    return p, t


def actions(client, tid):
    return [a["action"] for a in client.get(f"{T}/{tid}/activity").json()]


def test_assign_flow_and_activity(client, make_project, make_ticket):
    p, t = setup_ticket(make_project, make_ticket)
    assert client.get(f"{T}/{t['id']}/assignee").json()["assignee_id"] is None
    r = client.put(f"{T}/{t['id']}/assignee", json={"user_id": 2})
    assert r.status_code == 200 and r.json()["assignee_id"] == 2
    client.put(f"{T}/{t['id']}/assignee", json={"user_id": 1})
    client.put(f"{T}/{t['id']}/assignee", json={"user_id": 1})  # unchanged: no extra event
    assert actions(client, t["id"]).count("ticket.assigned") == 2
    client.put(f"{T}/{t['id']}/assignee", json={"user_id": None})
    assert client.get(f"{T}/{t['id']}/assignee").json()["assignee_id"] is None


def test_assigning_non_member_rejected(client, make_project, make_ticket):
    _, t = setup_ticket(make_project, make_ticket)
    r = client.put(f"{T}/{t['id']}/assignee", json={"user_id": 99})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_assignee"


def test_assignee_permissions(client, make_project, make_ticket):
    _, t = setup_ticket(make_project, make_ticket)
    url = f"{T}/{t['id']}/assignee"
    assert client.put(url, json={"user_id": 2}, headers=as_user(3)).status_code == 403
    assert client.put(url, json={"user_id": 2}, headers=as_user(9)).status_code == 404
    assert client.put(f"{T}/999/assignee", json={"user_id": 2}).status_code == 404
    assert client.get(url, headers=as_user(3)).status_code == 200


def test_only_reporter_can_change_assignee(client, make_project, make_ticket):
    _, t = setup_ticket(make_project, make_ticket)  # reported by user 1
    url = f"{T}/{t['id']}/assignee"
    r = client.put(url, json={"user_id": 3}, headers=as_user(2))  # member, not the reporter
    assert r.status_code == 403
    assert client.get(url).json()["assignee_id"] is None
    assert client.put(url, json={"user_id": 2}).status_code == 200  # reporter


def test_comment_crud_and_permissions(client, make_project, make_ticket):
    _, t = setup_ticket(make_project, make_ticket)
    url = f"{T}/{t['id']}/comments"
    assert client.post(url, json={"body": "nope"}, headers=as_user(3)).status_code == 403
    assert client.post(url, json={"body": ""}).status_code == 422
    assert client.post(url, json={"body": "   "}).status_code == 422
    c = client.post(url, json={"body": " hello "}, headers=as_user(2)).json()
    assert c["body"] == "hello" and c["author_id"] == 2 and c["edited_at"] is None
    client.post(url, json={"body": "second"})
    assert [x["body"] for x in client.get(url, headers=as_user(3)).json()] == ["hello", "second"]
    assert client.get(url, headers=as_user(9)).status_code == 404

    cu = f"/api/v1/comments/{c['id']}"
    assert client.patch(cu, json={"body": "hack"}).status_code == 403  # not the author
    r = client.patch(cu, json={"body": "edited"}, headers=as_user(2))
    assert r.json()["body"] == "edited" and r.json()["edited_at"] is not None
    assert client.delete(cu, headers=as_user(3)).status_code == 403  # viewer, not author
    assert client.delete(cu).status_code == 204  # admin may delete
    assert client.delete(cu).status_code == 404


def test_author_can_delete_own_comment(client, make_project, make_ticket):
    _, t = setup_ticket(make_project, make_ticket)
    c = client.post(f"{T}/{t['id']}/comments", json={"body": "x"}, headers=as_user(2)).json()
    assert client.delete(f"/api/v1/comments/{c['id']}", headers=as_user(2)).status_code == 204


def test_activity_written_for_each_event(client, make_project, make_ticket):
    p, t = setup_ticket(make_project, make_ticket)
    cols = client.get(f"/api/v1/projects/{p['id']}/board").json()["columns"]
    client.patch(f"{T}/{t['id']}", json={"title": "Renamed"})
    client.patch(f"/api/v1/cards/{t['id']}", json={"column_id": cols[1]["id"], "position": 0})
    client.put(f"{T}/{t['id']}/assignee", json={"user_id": 2})
    client.post(f"{T}/{t['id']}/comments", json={"body": "hi"})
    assert sorted(actions(client, t["id"])) == sorted(
        ["ticket.created", "ticket.updated", "ticket.moved", "ticket.assigned", "comment.added"]
    )
    page = client.get(f"/api/v1/projects/{p['id']}/activity", params={"page_size": 3}).json()
    # project.created + project.member_added x2 + the five ticket events
    assert page["total"] == 8 and len(page["items"]) == 3
    assert page["items"][0]["action"] == "comment.added"
    assert client.get(f"/api/v1/projects/{p['id']}/activity", headers=as_user(9)).status_code == 404

    client.delete(f"{T}/{t['id']}")
    acts = [a["action"] for a in client.get(f"/api/v1/projects/{p['id']}/activity").json()["items"]]
    assert acts[0] == "ticket.deleted"
    assert client.get(f"{T}/{t['id']}/comments").status_code == 404


def test_my_assigned(client, make_project, make_ticket):
    p = make_project(members={2: "member"})
    q = make_project(key="OTH", name="Other", members={2: "member"})
    t1, t2 = make_ticket(p["id"]), make_ticket(q["id"])
    t3 = make_ticket(p["id"])
    for t in (t1, t2):
        client.put(f"{T}/{t['id']}/assignee", json={"user_id": 2})
    client.put(f"{T}/{t3['id']}/assignee", json={"user_id": 1})
    mine = client.get("/api/v1/me/assigned", headers=as_user(2)).json()
    assert {(x["ticket_id"], x["project_id"]) for x in mine} == {
        (t1["id"], p["id"]),
        (t2["id"], q["id"]),
    }
    assert client.get("/api/v1/me/assigned", headers=as_user(7)).json() == []
    # once removed from a project, its tickets vanish from "my work"
    client.delete(f"/api/v1/projects/{q['id']}/members/2")
    mine = client.get("/api/v1/me/assigned", headers=as_user(2)).json()
    assert [x["ticket_id"] for x in mine] == [t1["id"]]


def test_stats_counts(client, make_project, make_ticket):
    p = make_project(members={2: "member"})
    a = make_ticket(p["id"], priority="urgent")
    b = make_ticket(p["id"], priority="low")
    make_ticket(p["id"], priority="low")
    client.put(f"{T}/{a['id']}/assignee", json={"user_id": 2})
    client.put(f"{T}/{b['id']}/assignee", json={"user_id": 2})
    s = client.get(f"/api/v1/projects/{p['id']}/stats").json()
    assert s["total"] == 3 and s["unassigned"] == 1
    assert s["per_assignee"] == [{"assignee_id": 2, "count": 2}]
    assert s["per_priority"] == [
        {"priority": "urgent", "count": 1},
        {"priority": "low", "count": 2},
    ]
    assert client.get(f"/api/v1/projects/{p['id']}/stats", headers=as_user(9)).status_code == 404


def test_my_assigned_status_filter(client, make_project, make_ticket):
    p, t = setup_ticket(make_project, make_ticket)
    t2 = make_ticket(p["id"], title="Second")
    for tid in (t["id"], t2["id"]):
        client.put(f"{T}/{tid}/assignee", json={"user_id": 2})
    board = client.get(f"/api/v1/projects/{p['id']}/board").json()["columns"]
    client.patch(f"/api/v1/cards/{t2['id']}", json={"column_id": board[1]["id"], "position": 0})
    me = as_user(2)
    allrows = client.get("/api/v1/me/assigned", headers=me).json()
    assert {(r["ticket_id"], r["status"]) for r in allrows} == {
        (t["id"], "To Do"),
        (t2["id"], "In Progress"),
    }
    rows = client.get("/api/v1/me/assigned?status=in progress", headers=me).json()
    assert [r["ticket_id"] for r in rows] == [t2["id"]]
    assert client.get("/api/v1/me/assigned?status=nope", headers=me).json() == []


def test_project_assignees_batch(client, make_project, make_ticket):
    p, t = setup_ticket(make_project, make_ticket)
    make_ticket(p["id"], title="Unassigned")
    client.put(f"{T}/{t['id']}/assignee", json={"user_id": 2})
    url = f"/api/v1/projects/{p['id']}/assignees"
    assert client.get(url).json() == [{"ticket_id": t["id"], "assignee_id": 2}]
    assert client.get(url, headers=as_user(3)).status_code == 200
    assert client.get(url, headers=as_user(9)).status_code == 404
