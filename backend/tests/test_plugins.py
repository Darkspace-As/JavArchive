import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.catalog.tables import metadata
from app.database.session import session
from app.main import app
from app.security.auth import require_admin


@pytest.fixture
def client():
    engine = sa.create_engine("sqlite://", poolclass=StaticPool,
                              connect_args={"check_same_thread": False})
    metadata.create_all(engine)

    def override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[session] = override
    with TestClient(app, base_url="http://localhost") as c:
        assert c.get("/api/v1/plugins").status_code == 401
        app.dependency_overrides[require_admin] = lambda: "admin"
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


def test_plugin_lifecycle(client):
    root = "/api/v1/plugins/javarchive.synthetic"
    assert client.post(root + "/run", json={}).status_code == 409
    assert client.put(root + "/config", json={
        "enabled": True, "config": {"count": 0}
    }).status_code == 422
    assert client.put(root + "/config", json={
        "enabled": True, "config": {"count": 2}
    }).status_code == 200
    result = client.post(root + "/run", json={})
    assert result.status_code == 200, result.text
    assert result.json()["produced"] == 2
    assert client.get("/api/v1/stats").json()["works"] == 0
    assert client.post(root + "/run", json={"mode": "import"}).json()["created"] == 2
    assert client.post(root + "/run", json={"mode": "import"}).json()["skipped"] == 2
    assert client.get("/api/v1/stats").json()["works"] == 2
    assert len(client.get(root + "/runs").json()) == 3
    assert client.put(root + "/config", json={"enabled": False}).status_code == 200
    assert client.post(root + "/run", json={}).status_code == 409
    assert client.get("/api/v1/stats").json()["works"] == 2


def test_plugin_failure(client, monkeypatch):
    root = "/api/v1/plugins/javarchive.synthetic"
    client.put(root + "/config", json={"enabled": True})
    def fail(*args):
        raise ValueError("secret internal detail")
    monkeypatch.setattr("app.plugins.service.execute", fail)
    response = client.post(root + "/run", json={})
    assert response.status_code == 422
    assert "secret internal detail" not in response.text
    assert client.get(root + "/runs").json()[0]["status"] == "failed"
