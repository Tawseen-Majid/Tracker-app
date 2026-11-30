from app.core import events
from app.core.security import create_access_token


def register(c, email="ann@example.com", name="Ann", password="password123"):
    return c.post(
        "/api/v1/auth/register", json={"email": email, "name": name, "password": password}
    )


def login(c, email="ann@example.com", password="password123"):
    return c.post("/api/v1/auth/login", json={"email": email, "password": password})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_and_login(anon_client):
    r = register(anon_client, email="Ann@Example.com")
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "ann@example.com"
    assert "password_hash" not in body

    r = login(anon_client)
    assert r.status_code == 200
    data = r.json()
    assert data["token_type"] == "bearer"
    me = anon_client.get("/api/v1/users/me", headers=bearer(data["access_token"]))
    assert me.status_code == 200
    assert me.json()["name"] == "Ann"


def test_register_duplicate_email(anon_client):
    assert register(anon_client).status_code == 201
    r = register(anon_client, email="ANN@example.com")
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "email_taken"


def test_register_validation(anon_client):
    r = register(anon_client, password="short")
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"
    assert register(anon_client, name="   ").status_code == 422
    assert register(anon_client, email="not-an-email").status_code == 422


def test_wrong_password(anon_client):
    register(anon_client)
    r = login(anon_client, password="wrongpassword")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "invalid_credentials"
    assert login(anon_client, email="nobody@example.com").status_code == 401


def test_me_without_token(anon_client):
    r = anon_client.get("/api/v1/users/me")
    assert r.status_code == 401
    assert r.json() == {
        "error": {"code": "unauthorized", "message": "Missing or invalid credentials"}
    }


def test_expired_and_invalid_token(anon_client):
    uid = register(anon_client).json()["id"]
    expired = create_access_token(uid, expires_minutes=-1)
    assert anon_client.get("/api/v1/users/me", headers=bearer(expired)).status_code == 401
    assert anon_client.get("/api/v1/users/me", headers=bearer("garbage")).status_code == 401
    # valid signature but the user no longer exists
    ghost = create_access_token(9999)
    assert anon_client.get("/api/v1/users/me", headers=bearer(ghost)).status_code == 401


def test_dev_auth_header_works_in_tests(anon_client):
    r = anon_client.get("/api/v1/users/me", headers={"X-Dev-User": "42"})
    assert r.status_code == 200
    assert r.json()["id"] == 42


def test_dev_auth_off_rejects_header(anon_client, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "dev_auth", False)
    r = anon_client.get("/api/v1/users/me", headers={"X-Dev-User": "1"})
    assert r.status_code == 401


def test_update_me_name_and_password(anon_client):
    register(anon_client)
    token = login(anon_client).json()["access_token"]
    h = bearer(token)
    r = anon_client.patch("/api/v1/users/me", json={"name": "Annie"}, headers=h)
    assert r.json()["name"] == "Annie"

    r = anon_client.patch(
        "/api/v1/users/me", json={"password": "newpassword1", "old_password": "nope"}, headers=h
    )
    assert r.status_code == 400
    r = anon_client.patch(
        "/api/v1/users/me",
        json={"password": "newpassword1", "old_password": "password123"},
        headers=h,
    )
    assert r.status_code == 200
    assert login(anon_client, password="newpassword1").status_code == 200


def test_search_and_ids(anon_client):
    register(anon_client, "ann@example.com", "Ann")
    register(anon_client, "bob@example.com", "Bob")
    register(anon_client, "cara@other.org", "Cara")
    h = {"X-Dev-User": "1"}
    r = anon_client.get("/api/v1/users", params={"q": "example"}, headers=h)
    assert [u["name"] for u in r.json()] == ["Ann", "Bob"]
    r = anon_client.get("/api/v1/users", params={"q": "car"}, headers=h)
    assert [u["name"] for u in r.json()] == ["Cara"]
    r = anon_client.get("/api/v1/users", params={"ids": "3,1"}, headers=h)
    assert [u["id"] for u in r.json()] == [1, 3]
    r = anon_client.get("/api/v1/users", params={"ids": "a,b"}, headers=h)
    assert r.status_code == 422
    assert anon_client.get("/api/v1/users").status_code == 401


def test_user_registered_event(anon_client):
    seen = []
    handler = events.on("user.registered")(lambda p, db: seen.append(p))
    try:
        register(anon_client)
    finally:
        events._handlers["user.registered"].remove(handler)
    assert seen == [{"user_id": 1, "email": "ann@example.com"}]


def test_service_contracts(db):
    from app.modules.auth import service

    u = service.register(db, "x@example.com", "X", "password123")
    assert service.get_user(db, u["id"]) == u
    assert service.get_user(db, 999) is None
    assert service.get_users(db, []) == []
    assert service.get_users(db, [u["id"], 999]) == [u]
