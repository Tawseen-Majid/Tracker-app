from app.core import events
from app.core.testing import as_user
from app.modules.board.models import Column
from app.modules.tickets.models import Ticket


def board(client, pid, **kw):
    return client.get(f"/api/v1/projects/{pid}/board", **kw).json()["columns"]


def test_seeding_on_project_creation(client, make_project, db):
    p = make_project()
    assert db.query(Column).filter_by(project_id=p["id"]).count() == 4
    cols = board(client, p["id"])
    assert [c["name"] for c in cols] == ["To Do", "In Progress", "Review", "Done"]
    assert all(c["cards"] == [] for c in cols)


def test_new_ticket_lands_in_first_column(client, make_project, make_ticket):
    p = make_project()
    t1 = make_ticket(p["id"])
    t2 = make_ticket(p["id"])
    cols = board(client, p["id"])
    assert cols[0]["cards"] == [
        {"ticket_id": t1["id"], "position": 0},
        {"ticket_id": t2["id"], "position": 1},
    ]


def test_move_renumbers_and_emits(client, make_project, make_ticket):
    p = make_project()
    ts = [make_ticket(p["id"], f"t{i}") for i in range(3)]
    cols = board(client, p["id"])
    todo, doing = cols[0]["id"], cols[1]["id"]
    seen = []
    h = events.on("ticket.moved")(lambda payload, db: seen.append(payload))
    try:
        r = client.patch(f"/api/v1/cards/{ts[0]['id']}", json={"column_id": doing, "position": 0})
        assert r.status_code == 200
        client.patch(f"/api/v1/cards/{ts[2]['id']}", json={"column_id": doing, "position": 0})
    finally:
        events._handlers["ticket.moved"].remove(h)
    cols = board(client, p["id"])
    assert cols[0]["cards"] == [{"ticket_id": ts[1]["id"], "position": 0}]
    assert cols[1]["cards"] == [
        {"ticket_id": ts[2]["id"], "position": 0},
        {"ticket_id": ts[0]["id"], "position": 1},
    ]
    assert seen[0] == {
        "ticket_id": ts[0]["id"],
        "project_id": p["id"],
        "actor_id": 1,
        "from_column": todo,
        "to_column": doing,
    }


def test_reorder_within_column_and_clamping(client, make_project, make_ticket):
    p = make_project()
    ts = [make_ticket(p["id"]) for _ in range(3)]
    todo = board(client, p["id"])[0]["id"]
    client.patch(f"/api/v1/cards/{ts[0]['id']}", json={"column_id": todo, "position": 99})
    order = [c["ticket_id"] for c in board(client, p["id"])[0]["cards"]]
    assert order == [ts[1]["id"], ts[2]["id"], ts[0]["id"]]


def test_move_errors(client, make_project, make_ticket):
    p = make_project(members={2: "viewer"})
    other = make_project(key="OTH")
    t = make_ticket(p["id"])
    todo = board(client, p["id"])[0]["id"]
    foreign = board(client, other["id"])[0]["id"]
    body = {"column_id": todo, "position": 0}
    assert (
        client.patch(f"/api/v1/cards/{t['id']}", json=body, headers=as_user(2)).status_code == 403
    )
    assert (
        client.patch(f"/api/v1/cards/{t['id']}", json=body, headers=as_user(9)).status_code == 404
    )
    assert client.patch("/api/v1/cards/999", json=body).status_code == 404
    bad = {"column_id": foreign, "position": 0}
    assert client.patch(f"/api/v1/cards/{t['id']}", json=bad).status_code == 422


def test_viewer_can_read_board_stranger_cannot(client, make_project):
    p = make_project(members={2: "viewer"})
    assert client.get(f"/api/v1/projects/{p['id']}/board", headers=as_user(2)).status_code == 200
    assert client.get(f"/api/v1/projects/{p['id']}/board", headers=as_user(9)).status_code == 404


def test_delete_ticket_removes_card_and_renumbers(client, make_project, make_ticket):
    p = make_project()
    ts = [make_ticket(p["id"]) for _ in range(3)]
    client.delete(f"/api/v1/tickets/{ts[0]['id']}")
    cards = board(client, p["id"])[0]["cards"]
    assert cards == [
        {"ticket_id": ts[1]["id"], "position": 0},
        {"ticket_id": ts[2]["id"], "position": 1},
    ]


def test_lazy_card_creation_for_tickets_without_cards(client, make_project, db):
    p = make_project()
    # a ticket that exists but whose "ticket.created" never reached the board
    db.add(Ticket(project_id=p["id"], number=1, title="Orphan", reporter_id=1))
    db.commit()
    cols = board(client, p["id"])
    assert [c["position"] for c in cols[0]["cards"]] == [0]
    assert len(cols[0]["cards"]) == 1


def test_lazy_columns_for_project_without_board(client, db):
    from app.modules.projects.models import Project, ProjectMember

    db.add(Project(id=50, key="OLD", name="Old", created_by=1))
    db.add(ProjectMember(project_id=50, user_id=1, role="admin"))
    db.commit()
    assert len(board(client, 50)) == 4


def test_column_crud(client, make_project, make_ticket):
    p = make_project(members={2: "member"})
    pid = p["id"]
    base = f"/api/v1/projects/{pid}/columns"
    assert client.post(base, json={"name": "QA"}, headers=as_user(2)).status_code == 403
    new = client.post(base, json={"name": "QA"}).json()
    assert new["name"] == "QA" and new["position"] == 4
    r = client.patch(f"{base}/{new['id']}", json={"name": "Testing"})
    assert r.json()["name"] == "Testing"
    assert client.patch(f"{base}/9999", json={"name": "x"}).status_code == 404

    ids = [c["id"] for c in board(client, pid)]
    r = client.put(f"{base}/order", json={"column_ids": list(reversed(ids))})
    assert r.status_code == 204
    assert [c["id"] for c in board(client, pid)] == list(reversed(ids))
    assert client.put(f"{base}/order", json={"column_ids": ids[:2]}).status_code == 422

    t = make_ticket(pid)
    first = board(client, pid)
    first_col = next(c for c in first if c["cards"])
    assert client.delete(f"{base}/{first_col['id']}").status_code == 409
    empty = next(c for c in first if not c["cards"])
    assert client.delete(f"{base}/{empty['id']}").status_code == 204
    after = board(client, pid)
    assert t["id"] in [c["ticket_id"] for col in after for c in col["cards"]]
    assert [c["position"] for c in after] == [0, 1, 2, 3]
