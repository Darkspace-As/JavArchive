import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.catalog.tables import metadata
from app.database.session import session
from app.main import app
from app.security import auth


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(auth, "credentials", lambda: ("admin", "test-password-long-enough"))
    auth._attempts.clear()
    engine = sa.create_engine("sqlite://", poolclass=StaticPool,
                              connect_args={"check_same_thread": False})
    metadata.create_all(engine)

    def override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[session] = override
    with TestClient(app, base_url="http://localhost") as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


def test_login_protected_logout(client):
    assert client.get("/api/v1/works").status_code == 401
    assert client.get("/api/v1/export/json").status_code == 401
    assert client.post("/api/v1/auth/login", json={
        "username": "admin", "password": "wrong"
    }).status_code == 401
    response = client.post("/api/v1/auth/login", json={
        "username": "admin", "password": "test-password-long-enough"
    })
    assert response.status_code == 200
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "SameSite=strict" in response.headers["set-cookie"]
    assert client.get("/api/v1/auth/me").json() == {"username": "admin"}
    assert client.get("/api/v1/stats").status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/works").status_code == 401


def test_limit_and_origin(client):
    data = {"username": "admin", "password": "wrong"}
    assert client.post("/api/v1/auth/login", json=data,
                       headers={"Origin": "https://example.org"}).status_code == 403
    for _ in range(8):
        assert client.post("/api/v1/auth/login", json=data).status_code == 401
    assert client.post("/api/v1/auth/login", json=data).status_code == 429


def test_security_audit_and_revoke(client):
    root = "/api/v1/system"
    assert client.get(root + "/status").status_code == 401
    assert client.post("/api/v1/auth/login", json={
        "username": "admin", "password": "wrong"
    }).status_code == 401
    assert client.post("/api/v1/auth/login", json={
        "username": "admin", "password": "test-password-long-enough"
    }).status_code == 200
    status = client.get(root + "/status").json()
    assert status["active_sessions"] == 1
    assert status["services"]["worker"]["status"] == "unknown"
    events = client.get(root + "/security-events").json()
    assert {e["event"] for e in events} == {"login_success", "login_failed"}
    assert "test-password" not in str(events)
    assert client.post(root + "/revoke-sessions").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401


def test_validation_does_not_echo_private_input(client):
    response = client.post("/api/v1/auth/login", json={
        "username": "admin", "password": {"private": "synthetic-secret-do-not-echo"}
    })
    assert response.status_code == 422
    assert "synthetic-secret-do-not-echo" not in response.text
    assert response.headers["cache-control"] == "no-store"


def test_oversized_password_does_not_echo_private_input(client):
    response = client.post("/api/v1/auth/login", json={
        "username": "admin", "password": "synthetic-secret-" * 40
    })
    assert response.status_code == 422
    assert "synthetic-secret-" not in response.text
    assert response.headers["cache-control"] == "no-store"


def test_logout_revokes_cookie_and_login_rotates_session(client):
    credentials = {"username": "admin", "password": "test-password-long-enough"}
    assert client.post("/api/v1/auth/login", json=credentials).status_code == 200
    first = client.cookies.get(auth.COOKIE)
    assert first
    assert client.post("/api/v1/auth/login", json=credentials).status_code == 200
    second = client.cookies.get(auth.COOKIE)
    assert second and second != first
    client.cookies.clear()
    old = client.get("/api/v1/auth/me", headers={"Cookie": f"{auth.COOKIE}={first}"})
    assert old.status_code == 401
    assert old.headers["cache-control"] == "no-store"
    active = {"Cookie": f"{auth.COOKIE}={second}"}
    assert client.get("/api/v1/auth/me", headers=active).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=active).status_code == 204
    assert client.get("/api/v1/auth/me", headers=active).status_code == 401
