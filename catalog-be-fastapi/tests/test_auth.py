from app.core.security import hash_password
from app.models.user import User


def _mk_user(db_session, email="user@example.com", password="password123", peran="user"):
    u = User(nama="User", email=email, password=hash_password(password), peran=peran, is_active=True)
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)
    return u


def test_register_success(client):
    res = client.post("/api/auth/register", json={
        "nama": "Budi",
        "email": "budi@example.com",
        "password": "password123",
        "password_confirmation": "password123",
    })
    assert res.status_code == 201
    body = res.json()
    assert body["status"] is True
    assert body["data"]["user"]["email"] == "budi@example.com"
    assert body["data"]["user"]["peran"] == "user"
    assert "password" not in body["data"]["user"]
    assert body["data"]["token"]


def test_register_duplicate_email_rejected(client, db_session):
    _mk_user(db_session, email="dup@example.com")
    res = client.post("/api/auth/register", json={
        "nama": "Budi",
        "email": "dup@example.com",
        "password": "password123",
        "password_confirmation": "password123",
    })
    assert res.status_code == 422
    body = res.json()
    assert body["status"] is False


def test_register_cannot_set_admin_role(client):
    # even if client sends peran, backend must ignore and create normal user
    res = client.post("/api/auth/register", json={
        "nama": "Hacker",
        "email": "hack@example.com",
        "password": "password123",
        "password_confirmation": "password123",
        "peran": "admin",
    })
    assert res.status_code == 201
    body = res.json()
    assert body["data"]["user"]["peran"] == "user"


def test_login_success(client, db_session):
    _mk_user(db_session, email="login@example.com", password="password123")
    res = client.post("/api/auth/login", json={"email": "login@example.com", "password": "password123"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] is True
    assert body["data"]["token"]
    assert body["data"]["user"]["email"] == "login@example.com"
    assert "password" not in body["data"]["user"]


def test_login_wrong_password_rejected(client, db_session):
    _mk_user(db_session, email="wrong@example.com", password="password123")
    res = client.post("/api/auth/login", json={"email": "wrong@example.com", "password": "badpass"})
    assert res.status_code == 401
    assert res.json()["status"] is False


def test_me_requires_token(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 401


def test_me_returns_current_user(client, db_session):
    _mk_user(db_session, email="me@example.com", password="password123")
    login = client.post("/api/auth/login", json={"email": "me@example.com", "password": "password123"})
    token = login.json()["data"]["token"]
    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] is True
    assert body["data"]["email"] == "me@example.com"
    assert "password" not in body["data"]


def test_change_password_validates_old_password(client, db_session):
    _mk_user(db_session, email="cp@example.com", password="password123")
    login = client.post("/api/auth/login", json={"email": "cp@example.com", "password": "password123"})
    token = login.json()["data"]["token"]
    res = client.post("/api/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"old_password": "wrongold", "new_password": "newpassword123"})
    assert res.status_code == 422
    assert res.json()["status"] is False


def test_change_password_success(client, db_session):
    _mk_user(db_session, email="cp2@example.com", password="password123")
    login = client.post("/api/auth/login", json={"email": "cp2@example.com", "password": "password123"})
    token = login.json()["data"]["token"]
    res = client.post("/api/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"old_password": "password123", "new_password": "newpassword123"})
    assert res.status_code == 200
    assert res.json()["status"] is True
    # can login with new password
    relogin = client.post("/api/auth/login", json={"email": "cp2@example.com", "password": "newpassword123"})
    assert relogin.status_code == 200
