import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.catalog.tables import metadata
from app.database.session import session
from app.main import app
from app.security.auth import require_admin

ROOT = "/api/v1/source-profiles"


@pytest.fixture
def client():
    engine = sa.create_engine("sqlite://", poolclass=StaticPool,
                              connect_args={"check_same_thread": False})
    metadata.create_all(engine)

    def override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[session] = override
    try:
        with TestClient(app, base_url="http://localhost") as c:
            assert c.get(ROOT).status_code == 401
            app.dependency_overrides[require_admin] = lambda: "admin"
            yield c
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def body(**overrides):
    return {"name": "Synthetic test", "plugin_id": "javarchive.synthetic",
            "config": {"count": 2}, **overrides}


def test_profile_preview(client):
    assert client.get(ROOT + "/providers").json()[0]["capabilities"]["offline"]
    saved = client.post(ROOT, json=body()).json()
    path = ROOT + "/" + saved["id"]
    assert not saved["enabled"]
    assert client.post(path + "/preview", json={}).status_code == 409
    assert client.put(path, json=body(enabled=True)).status_code == 422
    config = body(enabled=True, authorized=True, authorization_note="Synthetic fixture",
                  fields=["source_reference"])
    assert client.put(path, json=config).status_code == 200
    assert client.post(path + "/preview", json={}).status_code == 409
    assert client.put("/api/v1/plugins/javarchive.synthetic/config",
                      json={"enabled": True}).status_code == 200
    response = client.post(path + "/preview", json={})
    assert response.status_code == 200, response.text
    assert response.json()["produced"] == 2
    assert response.json()["works"][0]["source_reference"] == "synthetic fixture"
    assert client.get("/api/v1/stats").json()["works"] == 0
    assert client.post(path + "/preview", json={}).status_code == 429
    assert client.get(path).json()["last_status"] == "succeeded"


def test_lookup_and_unsupported_options(client):
    assert client.post(ROOT, json=body(mode="repair")).status_code == 422
    assert client.post(ROOT, json=body(fields=["duration_minutes"])).status_code == 422
    client.put("/api/v1/plugins/javarchive.synthetic/config", json={"enabled": True})
    saved = client.post(ROOT, json=body(mode="lookup", enabled=True, authorized=True,
                        authorization_note="Fictional fixture")).json()
    path = ROOT + "/" + saved["id"]
    assert client.post(path + "/preview", json={}).status_code == 422
    response = client.post(path + "/preview", json={"identifier": "demo-002"})
    assert response.status_code == 200, response.text
    assert response.json()["produced"] == 1
    assert set(response.json()["works"][0]) == {"namespace", "identifier", "title"}
