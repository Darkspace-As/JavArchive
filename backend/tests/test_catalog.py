import sqlalchemy as sa
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.catalog import session
from app.catalog.tables import metadata
from app.main import app
from app.security.auth import require_admin


@pytest.fixture
def client():
    engine = sa.create_engine("sqlite://", connect_args={"check_same_thread": False},
                              poolclass=StaticPool)

    @sa.event.listens_for(engine, "connect")
    def foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")

    metadata.create_all(engine)  # Unit-test fixture only; production uses Alembic.

    def override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[session] = override
    app.dependency_overrides[require_admin] = lambda: 'admin'
    with TestClient(app, base_url="http://localhost") as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def test_crud_and_archive(client):
    ref = client.post("/api/v1/references/people", json={"name": "Example Person"})
    assert ref.status_code == 201
    person = ref.json()["id"]
    data = {"namespace": "TEST", "identifier": " Ｆ-001 ", "title": "Synthetic example",
            "people_ids": [person, person]}
    result = client.post("/api/v1/works", json=data)
    assert result.status_code == 201
    work = result.json()
    assert work["identifier"] == "f-001" and work["people_ids"] == [person]
    assert client.post("/api/v1/works", json=data).status_code == 409
    url = "/api/v1/works/" + work["id"]
    data["title"] = "Revised"
    assert client.put(url, json=data).json()["title"] == "Revised"
    assert client.delete("/api/v1/references/people/" + person).status_code == 409
    assert client.delete(url).json()["archived"] is True
    assert client.get("/api/v1/works").json() == []
    assert client.post(url + "/restore").json()["archived"] is False
    assert {x["action"] for x in client.get(url + "/history").json()} == {
        "create", "update", "archive", "restore"
    }


def test_import_idempotent_and_csv(client):
    data = {"works": [{"namespace": "test", "identifier": "001", "title": "Example"}]}
    assert client.post("/api/v1/import/json", json=data).json() == {"created": 1, "skipped": 0}
    assert client.post("/api/v1/import/json", json=data).json() == {"created": 0, "skipped": 1}
    csv = client.get("/api/v1/export/csv").text
    result = client.post("/api/v1/import/csv", content=csv, headers={"Content-Type": "text/csv"})
    assert result.json() == {"created": 0, "skipped": 1}
    assert client.get("/api/v1/export/json").json()["works"][0]["title"] == "Example"


def test_atomic_import_and_invalid_reference(client):
    import uuid
    rows = {"works": [
        {"namespace": "test", "identifier": "1", "title": "First"},
        {"namespace": "test", "identifier": "2", "title": "Second",
         "studio_id": str(uuid.uuid4())},
    ]}
    assert client.post("/api/v1/import/json", json=rows).status_code == 422
    assert client.get("/api/v1/works").json() == []
    assert client.get("/api/v1/export/json").json() == {"works": []}
    assert client.post("/api/v1/works", json=rows["works"][0],
                       headers={"Origin": "https://untrusted.example"}).status_code == 403


def test_same_origin_and_reference_list(client):
    response = client.post("/api/v1/references/tags", json={"name": "Example tag"},
                           headers={"Origin": "http://localhost"})
    assert response.status_code == 201
    assert client.get("/api/v1/references/tags").json()[0]["name"] == "Example tag"
    assert client.get("/api/v1/works", headers={"Host": "untrusted.example"}).status_code == 400


def test_search_stats_and_related(client):
    tag = client.post("/api/v1/references/tags", json={"name": "Synthetic"}).json()["id"]
    body = {"namespace": "test", "identifier": "xyz-1", "title": "A sample",
            "tag_ids": [tag]}
    assert client.post("/api/v1/works", json=body).status_code == 201
    assert len(client.get("/api/v1/works?q=XYZ").json()) == 1
    assert len(client.get("/api/v1/works?q=sample").json()) == 1
    assert client.get("/api/v1/works?q=missing").json() == []
    assert len(client.get("/api/v1/works", params={"ref_kind": "tags", "ref_id": tag}).json()) == 1
    assert client.get("/api/v1/stats").json()["works"] == 1
