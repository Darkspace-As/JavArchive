from uuid import uuid4

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.catalog.tables import metadata
from app.database.session import session
from app.main import app
from app.security.auth import require_admin

ROOT = "/api/v1/personal"


@pytest.fixture
def setup():
    engine = sa.create_engine("sqlite://", poolclass=StaticPool,
                              connect_args={"check_same_thread": False})

    @sa.event.listens_for(engine, "connect")
    def enable_fk(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    metadata.create_all(engine)

    def override():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[session] = override
    try:
        with TestClient(app, base_url="http://localhost") as c:
            assert c.get(ROOT + "/summary").status_code == 401
            assert c.get(ROOT + "/export").status_code == 401
            app.dependency_overrides[require_admin] = lambda: "admin"
            response = c.post("/api/v1/works", json={
                "namespace": "test", "identifier": "fixture-001", "title": "Fixture"})
            assert response.status_code == 201, response.text
            yield c, response.json()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_record_revision_and_archive(setup):
    c, w = setup
    path = ROOT + "/works/" + w["id"]
    default = c.get(path).json()
    assert default["revision"] is None
    assert c.get(ROOT + "/summary").json()["records"] == 0
    assert c.put(path, json={"rating": 11}).status_code == 422
    body = {"favorite": True, "rating": 9, "watch_status": "watched",
            "note": "Private synthetic note", "personal_tags": ["Demo", "ｄｅｍｏ"], "revision": None}
    response = c.put(path, json=body)
    assert response.status_code == 200, response.text
    saved = response.json()
    assert saved["personal_tags"] == ["Demo"]
    assert c.put(path, json=body).status_code == 409
    assert c.get(ROOT + "/records?favorite=true&status=watched").json()[0]["work_id"] == w["id"]
    assert c.get(ROOT + "/summary").json()["average_rating"] == 9
    assert c.delete("/api/v1/works/" + w["id"]).status_code == 200
    assert c.get(path).json() == saved
    assert c.get(ROOT + "/records?favorite=true").json()[0]["archived"]
    assert c.post("/api/v1/works/" + w["id"] + "/restore", json={}).status_code == 200
    assert c.get(path).json() == saved
    events = c.get(ROOT + "/events").json()
    assert len(events) == 1
    assert "Private synthetic note" not in str(events)
    assert c.get(ROOT + "/export").json()["records"][0]["note"] == body["note"]


def test_collection_lifecycle(setup):
    c, w = setup
    created = c.post(ROOT + "/collections", json={"name": "Demo"})
    assert created.status_code == 201, created.text
    folder = created.json()
    assert c.post(ROOT + "/collections", json={"name": "Ｄｅｍｏ"}).status_code == 409
    path = ROOT + "/collections/" + folder["id"]
    member = path + "/items/" + w["id"]
    for _ in range(2):
        assert c.put(member, json={"enabled": True}).json()["enabled"]
    assert len(c.get(path + "/items").json()) == 1
    assert c.get(ROOT + "/works/" + w["id"] + "/collections").json()[0]["enabled"]
    assert c.put(path, json={"name": "Renamed"}).json()["name"] == "Renamed"
    assert c.get(ROOT + "/export").json()["memberships"][0]["collection_id"] == folder["id"]
    assert c.delete(path).status_code == 204
    assert c.get("/api/v1/works/" + w["id"]).status_code == 200
    assert c.get(ROOT + "/summary").json()["collections"] == 0


@pytest.mark.parametrize("kind", ["people", "studios", "series"])
def test_follow_lifecycle(setup, kind):
    c, _ = setup
    reference = c.post("/api/v1/references/" + kind, json={"name": "Fixture"}).json()
    path = ROOT + "/following/" + kind + "/" + reference["id"]
    assert c.get(path).json() == {"enabled": False}
    for _ in range(2):
        assert c.put(path, json={"enabled": True}).json()["enabled"]
    assert len(c.get(ROOT + "/following/" + kind).json()) == 1
    assert c.get(ROOT + "/summary").json()["following"][kind] == 1
    assert c.delete("/api/v1/references/" + kind + "/" + reference["id"]).status_code == 409
    assert c.put(path, json={"enabled": False}).json() == {"enabled": False}
    assert c.delete("/api/v1/references/" + kind + "/" + reference["id"]).status_code == 204


def test_explicit_viewing_diary(setup):
    c, work = setup
    path = ROOT + "/works/" + work["id"] + "/viewings"
    assert c.get(path).json() == {"count": 0, "last_viewed_on": None, "items": []}
    first = path + "/" + str(uuid4())
    second = path + "/" + str(uuid4())
    assert c.put(first, json={"viewed_on": "2026-02-30"}).status_code == 422
    for _ in range(2):
        response = c.put(first, json={"viewed_on": "2026-01-01"})
        assert response.status_code == 200, response.text
    assert c.put(first, json={"viewed_on": "2026-01-02"}).status_code == 409
    assert c.put(second, json={"viewed_on": "2026-01-03"}).status_code == 200
    page = c.get(path + "?limit=1").json()
    assert page["count"] == 2 and page["last_viewed_on"] == "2026-01-03"
    assert page["items"][0]["viewed_on"] == "2026-01-03"
    assert c.get(path + "?limit=1&offset=1").json()["items"][0]["viewed_on"] == "2026-01-01"
    assert c.get(ROOT + "/summary").json()["viewings"] == 2
    assert c.get(ROOT + "/works/" + work["id"]).json()["watch_status"] == "untracked"
    assert c.get(ROOT + "/events").json() == []
    assert len(c.get(ROOT + "/export").json()["viewings"]) == 2
    assert c.delete(second).status_code == 204
    assert c.delete(second).status_code == 204
    assert c.get(path).json()["last_viewed_on"] == "2026-01-01"
    assert c.delete("/api/v1/works/" + work["id"]).status_code == 200
    assert c.get(path).json()["count"] == 1
    assert c.get(ROOT + "/works/" + str(uuid4()) + "/viewings").status_code == 404
    del app.dependency_overrides[require_admin]
    assert c.get(path).status_code == 401
    assert c.put(first, json={"viewed_on": "2026-01-01"}).status_code == 401
    assert c.delete(first).status_code == 401


def test_diary_isolated_between_works(setup):
    c, work = setup
    another = c.post("/api/v1/works", json={
        "namespace": "test", "identifier": "fixture-002", "title": "Fixture two"}).json()
    viewing_id = str(uuid4())
    path = ROOT + "/works/" + work["id"] + "/viewings"
    other = ROOT + "/works/" + another["id"] + "/viewings"
    assert c.put(path + "/" + viewing_id, json={"viewed_on": "2026-01-01"}).status_code == 200
    assert c.get(other).json()["count"] == 0
    assert c.delete(other + "/" + viewing_id).status_code == 204
    assert c.get(path).json()["count"] == 1


def test_personal_shelves_before_pagination(setup):
    c, work = setup
    url = "/api/v1/works?shelf="
    assert c.get(url + "favorite").json() == []
    assert c.get(url + "unknown").status_code == 422
    path = ROOT + "/works/" + work["id"]
    assert c.put(path, json={"rating": 7, "favorite": True, "watch_status": "planned"}).is_success
    assert c.get(url + "viewed").json() == []
    assert c.put(path + "/viewings/" + str(uuid4()), json={"viewed_on": "2025-01-01"}).is_success
    for shelf in ("recent", "favorite", "rated", "viewed", "planned"):
        assert c.get(url + shelf + "&limit=1&q=fixture").json() == [work]
        assert not c.get(url + shelf + "&offset=1").json()
        assert not c.get(url + shelf + "&q=missing").json()
